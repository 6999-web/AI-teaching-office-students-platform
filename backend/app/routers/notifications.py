"""
通知API
提供通知列表查询、未读数量、标记已读等功能
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from backend.app.models.models import Notification, SysUser, get_db
from backend.app.routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/notifications", tags=["通知消息"])


# ==================== Pydantic Models ====================
class NotificationResponse(BaseModel):
    id: int
    user_id: int
    type: str
    title: str
    content: str
    related_id: Optional[int] = None
    related_type: Optional[str] = None
    is_read: bool
    created_at: datetime
    read_at: Optional[datetime] = None


class UnreadCountResponse(BaseModel):
    unread_count: int


class NotificationListResponse(BaseModel):
    items: List[NotificationResponse]
    total: int
    unread_count: int


# ==================== API接口 ====================
@router.get("", response_model=NotificationListResponse)
def get_notifications(
    limit: int = Query(20, ge=1, le=100, description="每页数量，默认20"),
    offset: int = Query(0, ge=0, description="偏移量"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """
    获取通知列表（分页，默认20条）
    自动过滤：只返回当前登录用户的消息
    """
    # 查询当前用户的通知
    query = db.query(Notification).filter(Notification.user_id == current_user.id)

    # 获取总数
    total = query.count()

    # 获取未读数量
    unread_count = query.filter(Notification.is_read == False).count()

    # 分页查询
    notifications = query.order_by(Notification.created_at.desc()).offset(offset).limit(limit).all()

    items = [
        NotificationResponse(
            id=n.id,
            user_id=n.user_id,
            type=n.type,
            title=n.title,
            content=n.content,
            related_id=n.related_id,
            related_type=n.related_type,
            is_read=n.is_read,
            created_at=n.created_at,
            read_at=n.read_at
        )
        for n in notifications
    ]

    return NotificationListResponse(
        items=items,
        total=total,
        unread_count=unread_count
    )


@router.get("/unread-count", response_model=UnreadCountResponse)
def get_unread_count(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取未读数量"""
    count = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).count()

    return UnreadCountResponse(unread_count=count)


@router.put("/{notification_id}/read")
def mark_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """标记单条已读"""
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()

    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.now()
        db.commit()

    return {"message": "已标记为已读"}


@router.put("/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """标记全部已读"""
    db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).update({
        Notification.is_read: True,
        Notification.read_at: datetime.now()
    })
    db.commit()

    return {"message": "已标记全部为已读"}
