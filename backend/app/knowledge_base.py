"""
知识库服务模块 - 模仿 OpenClaw 的知识库设计
功能：
- 分类管理
- FAQ 问答对存储与检索
- 关键词搜索
- Markdown 内容支持
"""
import re
import logging
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, func

from backend.app.models.models import KnowledgeCategory, KnowledgeItem

_log = logging.get_logger(__name__)


class KnowledgeBaseService:
    """知识库服务"""

    def __init__(self, db: Session):
        self.db = db
        self._index_cache: List[Dict] = []

    def rebuild_index(self):
        """重建搜索索引"""
        items = self.db.query(KnowledgeItem).filter(KnowledgeItem.enabled == True).all()
        self._index_cache = [
            {
                "id": item.id,
                "category_id": item.category_id,
                "title": item.title,
                "question": item.question,
                "answer": item.answer,
                "keywords": item.keywords.split(",") if item.keywords else [],
                "file_url": item.file_url
            }
            for item in items
        ]
        _log.info(f"知识库索引已更新: {len(self._index_cache)} 条记录")

    def search(self, query: str, limit: int = 5) -> List[Dict]:
        """
        搜索知识库
        支持标题、问题、关键词、内容匹配
        """
        if not query:
            return []

        query_lower = query.lower().strip()
        results = []

        # 评分排序
        scored = []
        for item in self._index_cache:
            score = 0
            matched = False

            # 精确匹配问题（最高分）
            if item["question"] and query_lower in item["question"].lower():
                score += 100
                matched = True

            # 精确匹配标题
            if item["title"] and query_lower in item["title"].lower():
                score += 80

            # 匹配关键词
            for kw in item["keywords"]:
                if kw.strip().lower() in query_lower:
                    score += 50
                    matched = True
                    break

            # 匹配答案内容
            if item["answer"] and query_lower in item["answer"].lower():
                score += 20

            if matched or score > 0:
                scored.append((score, item))

        # 按评分排序
        scored.sort(key=lambda x: x[0], reverse=True)

        # 返回结果
        for score, item in scored[:limit]:
            results.append({
                "id": item["id"],
                "title": item["title"],
                "question": item["question"],
                "answer": item["answer"],
                "file_url": item["file_url"],
                "score": score
            })

            # 增加查看次数
            self._increment_view_count(item["id"])

        return results

    def _increment_view_count(self, item_id: int):
        """增加查看次数"""
        try:
            item = self.db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
            if item:
                item.view_count += 1
                self.db.commit()
        except Exception as e:
            _log.warning(f"更新查看次数失败: {e}")

    def get_by_category(self, category_id: int, limit: int = 20) -> List[Dict]:
        """获取分类下的所有知识项"""
        items = self.db.query(KnowledgeItem).filter(
            KnowledgeItem.category_id == category_id,
            KnowledgeItem.enabled == True
        ).limit(limit).all()

        return [
            {
                "id": item.id,
                "title": item.title,
                "question": item.question,
                "answer": item.answer[:200] + "..." if len(item.answer or "") > 200 else item.answer,
                "view_count": item.view_count
            }
            for item in items
        ]

    def get_hot_items(self, limit: int = 10) -> List[Dict]:
        """获取热门知识项"""
        items = self.db.query(KnowledgeItem).filter(
            KnowledgeItem.enabled == True
        ).order_by(KnowledgeItem.view_count.desc()).limit(limit).all()

        return [
            {
                "id": item.id,
                "title": item.title,
                "question": item.question,
                "view_count": item.view_count
            }
            for item in items
        ]

    def get_item_by_id(self, item_id: int) -> Optional[Dict]:
        """根据ID获取知识项"""
        item = self.db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
        if item:
            return {
                "id": item.id,
                "category_id": item.category_id,
                "title": item.title,
                "question": item.question,
                "answer": item.answer,
                "keywords": item.keywords,
                "file_url": item.file_url,
                "view_count": item.view_count
            }
        return None

    # ========== 管理接口 ==========

    def create_category(self, name: str, description: str = "", parent_id: int = None) -> KnowledgeCategory:
        """创建分类"""
        category = KnowledgeCategory(
            name=name,
            description=description,
            parent_id=parent_id
        )
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        return category

    def get_all_categories(self) -> List[Dict]:
        """获取所有分类"""
        categories = self.db.query(KnowledgeCategory).all()
        return [
            {
                "id": c.id,
                "name": c.name,
                "description": c.description,
                "parent_id": c.parent_id
            }
            for c in categories
        ]

    def create_item(self, category_id: int, title: str, question: str,
                   answer: str, keywords: str = "", file_url: str = None) -> KnowledgeItem:
        """创建知识项"""
        item = KnowledgeItem(
            category_id=category_id,
            title=title,
            question=question,
            answer=answer,
            keywords=keywords,
            file_url=file_url
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        self.rebuild_index()
        return item

    def update_item(self, item_id: int, **kwargs) -> Optional[KnowledgeItem]:
        """更新知识项"""
        item = self.db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
        if item:
            for key, value in kwargs.items():
                if hasattr(item, key):
                    setattr(item, key, value)
            self.db.commit()
            self.rebuild_index()
            return item
        return None

    def delete_item(self, item_id: int) -> bool:
        """删除知识项"""
        item = self.db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
        if item:
            self.db.delete(item)
            self.db.commit()
            self.rebuild_index()
            return True
        return False


def get_knowledge_base_service(db: Session) -> KnowledgeBaseService:
    """获取知识库服务实例"""
    service = KnowledgeBaseService(db)
    service.rebuild_index()
    return service
