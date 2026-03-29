"""
AI 资讯路由
用于获取最新AI资讯并推送到QQ群
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from backend.app.models.models import (
    SysUser, QQRobotConfig, QQGroupBinding, get_db
)
from backend.app.routers.auth import get_current_user
import httpx
import asyncio
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai-news", tags=["AI资讯"])

# 资讯缓存
_news_cache = []
_cache_time = None


class NewsItem(BaseModel):
    """资讯条目"""
    id: Optional[int] = None
    title: str
    content: str
    source: str
    url: Optional[str] = None
    published_at: Optional[str] = None
    created_at: Optional[datetime] = None


class NewsResponse(BaseModel):
    news: List[NewsItem]


class PushRequest(BaseModel):
    """推送请求"""
    content: Optional[str] = None


async def fetch_ai_news_from_web() -> List[dict]:
    """
    从网络获取AI资讯
    这里使用模拟数据，实际可以接入各种资讯API
    """
    # 模拟AI资讯 - 实际生产中应该接入真实的资讯API
    # 例如：Hugging Face Blog, OpenAI Blog, 机器之心等
    mock_news = [
        {
            "title": "OpenAI发布GPT-4.5，展现更强推理能力",
            "content": "OpenAI最新发布的GPT-4.5在推理能力和多模态理解方面有显著提升...",
            "source": "OpenAI",
            "url": "https://openai.com"
        },
        {
            "title": "Meta推出Llama 4，开源大模型再升级",
            "content": "Meta最新发布的Llama 4在多项基准测试中表现优异，继续推进开源AI发展...",
            "source": "Meta AI",
            "url": "https://ai.meta.com"
        },
        {
            "title": "Google发布Gemini 2.0，超长上下文支持",
            "content": "Google DeepMind发布的Gemini 2.0支持100万token上下文窗口...",
            "source": "Google DeepMind",
            "url": "https://deepmind.google"
        },
        {
            "title": "Anthropic发布Claude 4，安全性进一步提升",
            "content": "Anthropic最新发布的Claude 4在安全性和帮助性方面达到新高度...",
            "source": "Anthropic",
            "url": "https://anthropic.com"
        },
        {
            "title": "国内AI动态：大模型备案数量突破200个",
            "content": "根据国家网信办最新数据，国内已备案大模型数量达到203个...",
            "source": "网信办",
            "url": "http://www.cac.gov.cn"
        }
    ]
    return mock_news


@router.get("/latest", response_model=NewsResponse)
async def get_latest_news(
    db: Session = Depends(get_db)
):
    """
    获取最新AI资讯
    """
    global _news_cache, _cache_time
    from datetime import timedelta

    # 缓存30分钟
    if _news_cache and _cache_time:
        if (datetime.now() - _cache_time) < timedelta(minutes=30):
            return NewsResponse(news=_news_cache)

    # 获取资讯
    try:
        news_data = await fetch_ai_news_from_web()
        _news_cache = [
            NewsItem(
                title=item.get("title", ""),
                content=item.get("content", ""),
                source=item.get("source", ""),
                url=item.get("url"),
                published_at=datetime.now().isoformat()
            )
            for item in news_data
        ]
        _cache_time = datetime.now()
        return NewsResponse(news=_news_cache)
    except Exception as e:
        logger.error(f"获取AI资讯失败: {e}")
        # 如果有缓存则返回缓存
        if _news_cache:
            return NewsResponse(news=_news_cache)
        raise HTTPException(status_code=500, detail=f"获取资讯失败: {str(e)}")


@router.post("/fetch")
async def fetch_news(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """
    手动触发资讯获取（刷新缓存）
    """
    global _news_cache, _cache_time

    try:
        news_data = await fetch_ai_news_from_web()
        _news_cache = [
            NewsItem(
                title=item.get("title", ""),
                content=item.get("content", ""),
                source=item.get("source", ""),
                url=item.get("url"),
                published_at=datetime.now().isoformat()
            )
            for item in news_data
        ]
        _cache_time = datetime.now()
        return {"message": "资讯获取成功", "count": len(_news_cache)}
    except Exception as e:
        logger.error(f"获取AI资讯失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/push")
async def push_news_to_groups(
    push_data: PushRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """
    推送资讯到绑定的QQ群
    """
    from backend.app.qq_pusher import get_pusher

    # 获取机器人配置
    config = db.query(QQRobotConfig).first()
    if not config or not config.app_id or not config.app_token:
        raise HTTPException(status_code=400, detail="机器人未配置")

    # 获取绑定的群
    groups = db.query(QQGroupBinding).all()
    if not groups:
        raise HTTPException(status_code=400, detail="没有绑定的群")

    # 如果没有提供内容，获取最新资讯
    content = push_data.content
    if not content:
        # 先获取最新资讯
        try:
            news_data = await fetch_ai_news_from_web()
            if news_data:
                lines = ["🤖 今日AI资讯速递:"]
                for i, news in enumerate(news_data[:3], 1):
                    lines.append(f"{i}. {news.get('title')}")
                    lines.append(f"   来源: {news.get('source')}")
                content = "\n".join(lines)
            else:
                content = "暂无最新资讯"
        except Exception as e:
            content = f"获取资讯失败: {str(e)}"

    # 发送消息
    pusher = get_pusher(config.app_id, config.app_token)
    success_count = 0
    failed_count = 0

    for group in groups:
        group_type = getattr(group, 'group_type', 'group')
        try:
            if group_type == 'channel':
                result = await pusher.send_message_to_channel(
                    channel_id=group.group_id,
                    content=content
                )
            else:
                result = await pusher.send_message_to_group(
                    group_id=group.group_id,
                    content=content
                )
            if result:
                success_count += 1
            else:
                failed_count += 1
        except Exception as e:
            logger.error(f"推送消息到群 {group.group_id} 失败: {e}")
            failed_count += 1

    await pusher.close()

    return {
        "message": f"推送完成",
        "success": success_count,
        "failed": failed_count
    }
