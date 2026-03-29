from typing import Dict, Set, Optional
from datetime import datetime
import json


class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        self.active_connections: Dict[str, Dict] = {}

    async def connect(self, sid: str, user_id: Optional[int] = None, class_id: Optional[int] = None, role: Optional[str] = None):
        """新连接建立"""
        self.active_connections[sid] = {
            "user_id": user_id,
            "class_id": class_id,
            "role": role,
            "connected_at": datetime.now()
        }

    def disconnect(self, sid: str):
        """连接断开"""
        if sid in self.active_connections:
            del self.active_connections[sid]

    def get_user_sids(self, user_id: int) -> list:
        """获取用户的所有连接SID"""
        return [sid for sid, info in self.active_connections.items() if info.get("user_id") == user_id]

    def get_class_sids(self, class_id: int) -> list:
        """获取班级的所有在线用户SID"""
        return [sid for sid, info in self.active_connections.items() if info.get("class_id") == class_id]

    def get_online_count(self, class_id: Optional[int] = None) -> int:
        """获取在线人数"""
        if class_id:
            return len(self.get_class_sids(class_id))
        return len(self.active_connections)


socket_manager = ConnectionManager()

_sio_server = None


def set_sio_server(sio_instance):
    """设置 SocketIO 服务器实例（在 main.py 初始化时调用）"""
    global _sio_server
    _sio_server = sio_instance


async def broadcast_to_class(class_id: int, event: str, data: dict):
    """向班级内所有在线用户广播"""
    if _sio_server:
        await _sio_server.emit(event, data, room=f"class_{class_id}")


async def notify_user(user_id: int, event: str, data: dict):
    """通知特定用户"""
    if _sio_server:
        sids = socket_manager.get_user_sids(user_id)
        for sid in sids:
            await _sio_server.emit(event, data, room=sid)


class SocketEvents:
    """Socket 事件定义"""

    CONNECT = "connect"
    DISCONNECT = "disconnect"
    JOIN_CLASS = "join_class"
    LEAVE_CLASS = "leave_class"

    NEW_POST = "new_post"
    NEW_REPLY = "new_reply"
    POST_AUDITED = "post_audited"

    WORK_AUDITED = "work_audited"

    DEFENSE_UPDATE = "defense_update"

    SCORE_PUBLISHED = "score_published"

    NOTIFICATION = "notification"


class EventPayloads:
    """事件载荷构建器"""

    @staticmethod
    def new_post(post_data: dict):
        return {
            "event": SocketEvents.NEW_POST,
            "data": {
                "id": post_data.get("id"),
                "class_id": post_data.get("class_id"),
                "title": post_data.get("title"),
                "content": post_data.get("content"),
                "author_name": post_data.get("author_name"),
                "created_at": post_data.get("created_at").isoformat() if isinstance(post_data.get("created_at"), datetime) else str(post_data.get("created_at")),
                "audit_status": post_data.get("audit_status"),
                "tags": post_data.get("tags") or []
            }
        }

    @staticmethod
    def new_reply(post_id: int, reply_data: dict):
        return {
            "event": SocketEvents.NEW_REPLY,
            "data": {
                "post_id": post_id,
                "id": reply_data.get("id"),
                "author_name": reply_data.get("author_name"),
                "content": reply_data.get("content"),
                "created_at": reply_data.get("created_at").isoformat() if isinstance(reply_data.get("created_at"), datetime) else str(reply_data.get("created_at"))
            }
        }

    @staticmethod
    def post_audited(post_id: int, status: str, author_id: int, reason: str = None):
        message = f"您的帖子已{ '通过' if status == 'APPROVED' else '驳回' }审核"
        if status == "REJECTED" and reason:
            message += f"，原因：{reason}"
        return {
            "event": SocketEvents.POST_AUDITED,
            "data": {
                "post_id": post_id,
                "status": status,
                "author_id": author_id,
                "reason": reason,
                "message": message
            }
        }

    @staticmethod
    def work_audited(work_id: int, status: str, title: str, uploader_id: int, class_id: int):
        return {
            "event": SocketEvents.WORK_AUDITED,
            "data": {
                "work_id": work_id,
                "title": title,
                "status": status,
                "uploader_id": uploader_id,
                "class_id": class_id,
                "message": f"作品「{title}」已{ '通过' if status == 'APPROVED' else '驳回' }审核"
            }
        }

    @staticmethod
    def defense_update(project_id: int, stage: str, student_group_id: str, class_id: int):
        return {
            "event": SocketEvents.DEFENSE_UPDATE,
            "data": {
                "project_id": project_id,
                "stage": stage,
                "student_group_id": student_group_id,
                "class_id": class_id,
                "message": f"答辩状态已更新：{stage}"
            }
        }

    @staticmethod
    def notification(user_id: int, title: str, message: str, type: str = "info"):
        return {
            "event": SocketEvents.NOTIFICATION,
            "data": {
                "user_id": user_id,
                "title": title,
                "message": message,
                "type": type,
                "timestamp": datetime.now().isoformat()
            }
        }


socket_events = SocketEvents()
event_payloads = EventPayloads()
