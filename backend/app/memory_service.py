"""
记忆服务模块 - 模仿 OpenClaw 的记忆系统设计
功能：
- 用户会话管理
- 对话历史存储
- 用户偏好保存
- 上下文记忆提取
"""
import json
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from backend.app.models.models import UserSession, ConversationMemory, UserPreference

_log = logging.get_logger(__name__)


class MemoryService:
    """记忆服务"""

    def __init__(self, db: Session):
        self.db = db
        self.max_history_per_session = 20  # 每个会话最大保留消息数

    # ========== 会话管理 ==========

    def get_or_create_session(self, platform: str, user_id: str, session_key: str = None) -> UserSession:
        """
        获取或创建会话
        如果 session_key 为 None，则使用 user_id 作为唯一会话
        """
        if not session_key:
            session_key = f"{platform}:{user_id}"

        session = self.db.query(UserSession).filter(
            UserSession.platform == platform,
            UserSession.user_id == user_id
        ).first()

        if not session:
            session = UserSession(
                platform=platform,
                user_id=user_id,
                session_key=session_key
            )
            self.db.add(session)
            self.db.commit()
            self.db.refresh(session)
            _log.info(f"创建新会话: {session_key}")

        # 更新最后活动时间
        session.last_message_at = datetime.now()
        self.db.commit()

        return session

    def get_recent_sessions(self, platform: str = None, hours: int = 24) -> List[Dict]:
        """获取最近活跃的会话"""
        since = datetime.now() - timedelta(hours=hours)

        query = self.db.query(UserSession)
        if platform:
            query = query.filter(UserSession.platform == platform)

        sessions = query.filter(UserSession.last_message_at >= since).order_by(
            desc(UserSession.last_message_at)
        ).all()

        return [
            {
                "id": s.id,
                "platform": s.platform,
                "user_id": s.user_id,
                "session_key": s.session_key,
                "last_message_at": s.last_message_at.isoformat() if s.last_message_at else None
            }
            for s in sessions
        ]

    # ========== 对话历史 ==========

    def add_message(self, platform: str, user_id: str, role: str, content: str) -> ConversationMemory:
        """
        添加对话消息
        role: "user" 或 "assistant"
        """
        session = self.get_or_create_session(platform, user_id)

        message = ConversationMemory(
            session_id=session.id,
            role=role,
            content=content
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        # 清理过长的历史
        self._cleanup_history(session.id)

        return message

    def get_conversation_history(self, platform: str, user_id: str, limit: int = 10) -> List[Dict]:
        """获取对话历史"""
        session = self.db.query(UserSession).filter(
            UserSession.platform == platform,
            UserSession.user_id == user_id
        ).first()

        if not session:
            return []

        messages = self.db.query(ConversationMemory).filter(
            ConversationMemory.session_id == session.id
        ).order_by(desc(ConversationMemory.created_at)).limit(limit).all()

        # 按时间正序返回
        messages = list(reversed(messages))

        return [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at.isoformat() if m.created_at else None
            }
            for m in messages
        ]

    def get_conversation_for_ai(self, platform: str, user_id: str, limit: int = 6) -> List[Dict]:
        """
        获取用于 AI 对话的上下文历史
        返回格式符合 OpenAI messages 格式
        """
        history = self.get_conversation_history(platform, user_id, limit)

        # 转换为 AI 对话格式
        return [
            {
                "role": "user" if m["role"] == "user" else "assistant",
                "content": m["content"]
            }
            for m in history
        ]

    def _cleanup_history(self, session_id: int):
        """清理过长的历史记录"""
        count = self.db.query(ConversationMemory).filter(
            ConversationMemory.session_id == session_id
        ).count()

        if count > self.max_history_per_session:
            # 删除最旧的消息
            old_messages = self.db.query(ConversationMemory).filter(
                ConversationMemory.session_id == session_id
            ).order_by(ConversationMemory.created_at.asc()).limit(count - self.max_history_per_session).all()

            for msg in old_messages:
                self.db.delete(msg)
            self.db.commit()

    def clear_session_history(self, platform: str, user_id: str) -> bool:
        """清除会话历史"""
        session = self.db.query(UserSession).filter(
            UserSession.platform == platform,
            UserSession.user_id == user_id
        ).first()

        if session:
            self.db.query(ConversationMemory).filter(
                ConversationMemory.session_id == session.id
            ).delete()
            self.db.commit()
            return True
        return False

    # ========== 用户偏好 ==========

    def set_preference(self, platform: str, user_id: str, key: str, value: Any) -> UserPreference:
        """设置用户偏好"""
        pref = self.db.query(UserPreference).filter(
            UserPreference.platform == platform,
            UserPreference.user_id == user_id,
            UserPreference.preference_key == key
        ).first()

        if pref:
            pref.preference_value = json.dumps(value)
            pref.updated_at = datetime.now()
        else:
            pref = UserPreference(
                platform=platform,
                user_id=user_id,
                preference_key=key,
                preference_value=json.dumps(value)
            )
            self.db.add(pref)

        self.db.commit()
        self.db.refresh(pref)
        return pref

    def get_preference(self, platform: str, user_id: str, key: str, default: Any = None) -> Any:
        """获取用户偏好"""
        pref = self.db.query(UserPreference).filter(
            UserPreference.platform == platform,
            UserPreference.user_id == user_id,
            UserPreference.preference_key == key
        ).first()

        if pref:
            try:
                return json.loads(pref.preference_value)
            except json.JSONDecodeError:
                return pref.preference_value
        return default

    def get_all_preferences(self, platform: str, user_id: str) -> Dict[str, Any]:
        """获取用户所有偏好"""
        prefs = self.db.query(UserPreference).filter(
            UserPreference.platform == platform,
            UserPreference.user_id == user_id
        ).all()

        result = {}
        for pref in prefs:
            try:
                result[pref.preference_key] = json.loads(pref.preference_value)
            except json.JSONDecodeError:
                result[pref.preference_key] = pref.preference_value

        return result

    # ========== 记忆分析（高级功能） ==========

    def extract_facts(self, platform: str, user_id: str) -> List[Dict]:
        """
        从对话历史中提取关键信息
        这是一个简化版本，OpenClaw 使用更复杂的 NLP 分析
        """
        history = self.get_conversation_history(platform, user_id, limit=50)

        facts = []
        # 简化实现：提取包含特定关键词的句子
        keywords = ["我叫", "我是", "喜欢", "想要", "需要", "在学", "在教"]

        for msg in history:
            if msg["role"] == "user":
                content = msg["content"]
                for kw in keywords:
                    if kw in content:
                        facts.append({
                            "type": "observation",
                            "content": content,
                            "timestamp": msg["created_at"]
                        })
                        break

        return facts


def get_memory_service(db: Session) -> MemoryService:
    """获取记忆服务实例"""
    return MemoryService(db)
