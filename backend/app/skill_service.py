"""
技能服务模块 - 模仿 OpenClaw 的 SKILL.md 提示词包模式
核心概念：
- Skill = 提示词包，包含如何完成任务的指令
- SkillReference = 参考资料，按需加载到上下文
- 触发方式：关键词或正则匹配
"""
import re
import logging
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session

from backend.app.models.models import Skill, SkillReference

_log = logging.get_logger(__name__)


class SkillService:
    """
    技能服务 - 模仿 OpenClaw
    技能 = SKILL.md 提示词包
    """

    def __init__(self, db: Session):
        self.db = db
        self._skills_cache: List[Dict] = []

    def load_to_cache(self):
        """加载所有启用的技能到缓存"""
        skills = self.db.query(Skill).filter(Skill.enabled == True).order_by(Skill.priority.desc()).all()
        self._skills_cache = [
            {
                "id": s.id,
                "name": s.name,
                "description": s.description,
                "emoji": s.emoji,
                "prompt": s.prompt,  # 核心提示词
                "command_keyword": s.command_keyword or "",
                "command_pattern": s.command_pattern or "",
                "priority": s.priority,
                "requires_bins": s.requires_bins,
                "requires_env": s.requires_env
            }
            for s in skills
        ]
        _log.info(f"技能缓存已更新: {len(self._skills_cache)} 个技能")

    def get_all_skills(self) -> List[Dict]:
        """获取所有技能"""
        return self._skills_cache

    def get_skill_by_name(self, name: str) -> Optional[Dict]:
        """根据名称获取技能"""
        for skill in self._skills_cache:
            if skill["name"] == name:
                return skill
        return None

    def match_skill(self, message: str, context: Optional[Dict] = None) -> Optional[Dict]:
        """
        匹配技能
        模仿 OpenClaw：模型看到可用技能列表，按 SKILL.md 指令执行

        匹配优先级：
        1. command_pattern 正则匹配
        2. command_keyword 关键词匹配
        """
        message_lower = message.lower().strip()

        # 按优先级排序
        sorted_skills = sorted(self._skills_cache, key=lambda x: x["priority"], reverse=True)

        for skill in sorted_skills:
            # 正则匹配
            if skill.get("command_pattern"):
                try:
                    if re.search(skill["command_pattern"], message_lower):
                        _log.info(f"正则匹配技能: {skill['name']}")
                        return skill
                except re.error as e:
                    _log.warning(f"正则表达式错误: {skill['command_pattern']} - {e}")

            # 关键词匹配
            if skill.get("command_keyword"):
                keyword = skill["command_keyword"].lower()
                if keyword in message_lower:
                    _log.info(f"关键词匹配技能: {skill['name']}")
                    return skill

        return None

    def get_prompt(self, skill: Dict, context: Optional[Dict] = None) -> str:
        """
        获取技能的提示词
        模仿 OpenClaw：SKILL.md 内容注入
        """
        prompt = skill.get("prompt", "")

        # 模板变量替换
        if context:
            for key, value in context.items():
                placeholder = f"{{{key}}}"
                prompt = prompt.replace(placeholder, str(value))

        return prompt

    def get_skill_with_references(self, skill_id: int) -> Optional[Dict]:
        """获取技能及其参考资料"""
        skill = self.db.query(Skill).filter(Skill.id == skill_id).first()
        if not skill:
            return None

        references = self.db.query(SkillReference).filter(
            SkillReference.skill_id == skill_id
        ).all()

        return {
            "id": skill.id,
            "name": skill.name,
            "description": skill.description,
            "emoji": skill.emoji,
            "prompt": skill.prompt,
            "command_keyword": skill.command_keyword,
            "command_pattern": skill.command_pattern,
            "references": [
                {
                    "id": ref.id,
                    "title": ref.title,
                    "content": ref.content,
                    "keywords": ref.keywords
                }
                for ref in references
            ]
        }

    def search_references(self, skill_id: int, query: str) -> List[Dict]:
        """搜索技能的相关参考资料"""
        refs = self.db.query(SkillReference).filter(
            SkillReference.skill_id == skill_id
        ).all()

        results = []
        query_lower = query.lower()

        for ref in refs:
            # 匹配标题或关键词
            if ref.title and query_lower in ref.title.lower():
                results.append({"id": ref.id, "title": ref.title, "content": ref.content})
            elif ref.keywords:
                keywords = ref.keywords.lower().split(",")
                for kw in keywords:
                    if kw.strip() in query_lower:
                        results.append({"id": ref.id, "title": ref.title, "content": ref.content})
                        break

        return results

    # ========== 管理接口 ==========

    def create_skill(self, name: str, description: str = "", prompt: str = "",
                    command_keyword: str = "", command_pattern: str = "",
                    priority: int = 0) -> Skill:
        """创建技能"""
        skill = Skill(
            name=name,
            description=description,
            prompt=prompt,
            command_keyword=command_keyword,
            command_pattern=command_pattern,
            priority=priority
        )
        self.db.add(skill)
        self.db.commit()
        self.db.refresh(skill)
        self.load_to_cache()
        return skill

    def add_reference(self, skill_id: int, title: str, content: str = "",
                    file_path: str = None, keywords: str = "") -> SkillReference:
        """添加参考资料"""
        ref = SkillReference(
            skill_id=skill_id,
            title=title,
            content=content,
            file_path=file_path,
            keywords=keywords
        )
        self.db.add(ref)
        self.db.commit()
        self.db.refresh(ref)
        return ref


def get_skill_service(db: Session) -> SkillService:
    """获取技能服务实例"""
    service = SkillService(db)
    service.load_to_cache()
    return service
