from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from backend.app.models.models import SysUser, ForumPost, ForumReply, ForumLike, EduClassStudent, UserStickerPackage, UserSticker, get_db
from backend.app.routers.auth import get_current_user, get_current_user_optional
from backend.app import socket_service
from backend.app.services.notification_service import NotificationService

router = APIRouter(prefix="/api/v1/forum", tags=["课程论坛"])

def _is_sqlite(db: Session) -> bool:
    return getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"


def _next_id(db: Session, model) -> int:
    current = db.query(func.max(model.id)).scalar()
    return int((current or 0) + 1)


# ==================== Pydantic Models ====================
class PostCreate(BaseModel):
    class_id: int
    title: str
    content: str
    tags: Optional[List[str]] = None


class PostResponse(BaseModel):
    id: int
    class_id: int
    author_id: int
    author_name: str
    title: str
    content: str
    audit_status: str
    tags: Optional[List[str]] = None
    created_at: datetime
    reply_count: int = 0
    like_count: int = 0
    is_liked: bool = False


class ReplyCreate(BaseModel):
    content: str


class ReplyResponse(BaseModel):
    id: int
    author_name: str
    content: str
    created_at: datetime


class PostDetailResponse(PostResponse):
    replies: List[ReplyResponse] = []


# ==================== API接口 ====================
@router.post("/posts", response_model=PostResponse)
async def create_post(
    post_data: PostCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """发布新帖"""
    post = ForumPost(
        class_id=post_data.class_id,
        author_id=current_user.id,
        title=post_data.title,
        content=post_data.content,
        audit_status="PENDING",
        tags=",".join(post_data.tags) if post_data.tags else None
    )
    if _is_sqlite(db):
        post.id = _next_id(db, ForumPost)
    db.add(post)
    db.commit()
    db.refresh(post)

    post_response = PostResponse(
        id=post.id,
        class_id=post.class_id,
        author_id=post.author_id,
        author_name=current_user.real_name,
        title=post.title,
        content=post.content,
        audit_status=post.audit_status,
        tags=post.tags.split(",") if post.tags else [],
        created_at=post.created_at,
        reply_count=0,
        like_count=0
    )

    # 实时推送 - 通知教师有新帖子待审核
    await socket_service.broadcast_to_class(
        post.class_id,
        socket_service.socket_events.NEW_POST,
        socket_service.event_payloads.new_post({
            "id": post.id,
            "class_id": post.class_id,
            "title": post.title,
            "content": post.content,
            "author_name": current_user.real_name,
            "created_at": post.created_at,
            "audit_status": post.audit_status,
            "tags": post.tags.split(",") if post.tags else []
        })
    )

    return post_response


@router.get("/posts", response_model=List[PostResponse])
def get_posts(
    class_id: Optional[int] = None,
    audit_status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取帖子列表"""
    query = db.query(ForumPost)

    if class_id:
        query = query.filter(ForumPost.class_id == class_id)
    
    # 学生只能看自己班级的帖子
    if current_user and current_user.role == "STUDENT":
        class_students = db.query(EduClassStudent).filter(EduClassStudent.student_id == current_user.id).all()
        student_class_ids = [cs.class_id for cs in class_students]
        if student_class_ids:
            query = query.filter(ForumPost.class_id.in_(student_class_ids))
        else:
            query = query.filter(ForumPost.id == 0)  # 无班级则无帖子
    elif class_id:
        query = query.filter(ForumPost.class_id == class_id)

    # 未登录只能看已审核；学生可看已审核 + 自己发布的帖子（含待审核/驳回）
    if not current_user:
        query = query.filter(ForumPost.audit_status == "APPROVED")
    elif current_user.role == "STUDENT":
        query = query.filter(or_(ForumPost.audit_status == "APPROVED", ForumPost.author_id == current_user.id))
    elif audit_status:
        query = query.filter(ForumPost.audit_status == audit_status)

    posts = query.order_by(ForumPost.created_at.desc()).offset(offset).limit(limit).all()

    result = []
    for post in posts:
        author = db.query(SysUser).filter(SysUser.id == post.author_id).first()
        reply_count = db.query(ForumReply).filter(ForumReply.post_id == post.id).count()
        is_liked = False
        if current_user:
            existing_like = db.query(ForumLike).filter(
                ForumLike.post_id == post.id,
                ForumLike.user_id == current_user.id
            ).first()
            is_liked = existing_like is not None
        result.append(PostResponse(
            id=post.id,
            class_id=post.class_id,
            author_id=post.author_id,
            author_name=author.real_name if author else "未知",
            title=post.title,
            content=post.content,
            audit_status=post.audit_status,
            tags=post.tags.split(",") if getattr(post, "tags", None) else [],
            created_at=post.created_at,
            reply_count=reply_count,
            like_count=post.like_count or 0,
            is_liked=is_liked
        ))
    return result


@router.get("/posts/{post_id}", response_model=PostDetailResponse)
def get_post_detail(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user_optional)
):
    """获取帖子详情"""
    post = db.query(ForumPost).filter(ForumPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")

    # 数据隔离：学生只能查看自己班级的帖子
    if current_user and current_user.role == "STUDENT":
        student_classes = db.query(EduClassStudent.class_id).filter(
            EduClassStudent.student_id == current_user.id
        ).all()
        class_ids = [c[0] for c in student_classes]
        if post.class_id not in class_ids and post.audit_status != "APPROVED":
            raise HTTPException(status_code=403, detail="无权查看此帖子")

    author = db.query(SysUser).filter(SysUser.id == post.author_id).first()

    # 检查当前用户是否点赞
    is_liked = False
    if current_user:
        existing_like = db.query(ForumLike).filter(
            ForumLike.post_id == post_id,
            ForumLike.user_id == current_user.id
        ).first()
        is_liked = existing_like is not None

    # 获取回复
    replies = db.query(ForumReply).filter(ForumReply.post_id == post_id).order_by(ForumReply.created_at).all()
    reply_list = []
    for reply in replies:
        reply_author = db.query(SysUser).filter(SysUser.id == reply.author_id).first()
        reply_list.append(ReplyResponse(
            id=reply.id,
            author_name=reply_author.real_name if reply_author else "未知",
            content=reply.content,
            created_at=reply.created_at
        ))

    return PostDetailResponse(
        id=post.id,
        class_id=post.class_id,
        author_id=post.author_id,
        author_name=author.real_name if author else "未知",
        title=post.title,
        content=post.content,
        audit_status=post.audit_status,
        tags=post.tags.split(",") if getattr(post, "tags", None) else [],
        created_at=post.created_at,
        replies=reply_list,
        reply_count=len(reply_list),
        like_count=post.like_count or 0,
        is_liked=is_liked
    )


@router.post("/posts/{post_id}/view")
def increment_view_count(
    post_id: int,
    db: Session = Depends(get_db)
):
    """增加帖子浏览次数"""
    post = db.query(ForumPost).filter(ForumPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    post.view_count = (post.view_count or 0) + 1
    db.commit()
    return {"view_count": post.view_count}


@router.post("/posts/{post_id}/replies", response_model=ReplyResponse)
async def create_reply(
    post_id: int,
    reply_data: ReplyCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """新增跟帖/评论"""
    post = db.query(ForumPost).filter(ForumPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")

    reply = ForumReply(
        post_id=post_id,
        author_id=current_user.id,
        content=reply_data.content
    )
    if _is_sqlite(db):
        reply.id = _next_id(db, ForumReply)
    db.add(reply)
    db.commit()
    db.refresh(reply)

    reply_response = ReplyResponse(
        id=reply.id,
        author_name=current_user.real_name,
        content=reply.content,
        created_at=reply.created_at
    )

    # 实时推送 - 通知帖子作者和班级用户有新回复
    await socket_service.broadcast_to_class(
        post.class_id,
        socket_service.socket_events.NEW_REPLY,
        socket_service.event_payloads.new_reply(post_id, {
            "id": reply.id,
            "author_name": current_user.real_name,
            "content": reply.content,
            "created_at": reply.created_at
        })
    )

    # 如果回复者不是作者，单独通知作者
    if post.author_id != current_user.id:
        print(f"回复通知: post_id={post.id}, author_id={post.author_id}, replier={current_user.real_name}")
        try:
            await socket_service.notify_user(
                post.author_id,
                socket_service.socket_events.NOTIFICATION,
                socket_service.event_payloads.notification(
                    post.author_id,
                    "收到新回复",
                    f"{current_user.real_name} 回复了您的帖子「{post.title}」",
                    "info"
                )
            )

            # 添加通知记录
            await NotificationService.notify_post_reply(
                db, post.id, post.author_id, current_user.real_name, post.title
            )
        except Exception as e:
            print(f"回复通知失败: {e}")

    return reply_response


# ==================== 点赞功能 ====================
@router.post("/posts/{post_id}/like")
async def like_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """点赞帖子"""
    post = db.query(ForumPost).filter(ForumPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")

    # 检查是否已点赞
    existing_like = db.query(ForumLike).filter(
        ForumLike.post_id == post_id,
        ForumLike.user_id == current_user.id
    ).first()

    if existing_like:
        return {"status": "success", "message": "已点赞", "liked": True, "like_count": post.like_count}

    # 创建点赞记录
    like = ForumLike(
        post_id=post_id,
        user_id=current_user.id
    )
    if _is_sqlite(db):
        like.id = _next_id(db, ForumLike)
    db.add(like)

    # 增加点赞数
    post.like_count = (post.like_count or 0) + 1
    db.commit()
    db.refresh(post)

    # 通知帖子作者（如果不是自己点赞）
    if post.author_id != current_user.id:
        print(f"点赞通知: post_id={post.id}, author_id={post.author_id}, liker={current_user.real_name}")
        try:
            await NotificationService.notify_post_liked(
                db, post.id, post.author_id, current_user.real_name or current_user.username, post.title
            )
        except Exception as e:
            print(f"点赞通知失败: {e}")

    return {"status": "success", "message": "点赞成功", "liked": True, "like_count": post.like_count}


@router.delete("/posts/{post_id}/like")
async def unlike_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """取消点赞帖子"""
    post = db.query(ForumPost).filter(ForumPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")

    # 检查是否已点赞
    existing_like = db.query(ForumLike).filter(
        ForumLike.post_id == post_id,
        ForumLike.user_id == current_user.id
    ).first()

    if not existing_like:
        return {"status": "success", "message": "未点赞", "liked": False, "like_count": post.like_count}

    # 删除点赞记录
    db.delete(existing_like)

    # 减少点赞数
    post.like_count = max(0, (post.like_count or 0) - 1)
    db.commit()
    db.refresh(post)

    return {"status": "success", "message": "取消点赞成功", "liked": False, "like_count": post.like_count}


@router.get("/posts/{post_id}/like/status")
def get_like_status(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user_optional)
):
    """获取点赞状态和数量"""
    post = db.query(ForumPost).filter(ForumPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")

    is_liked = False
    if current_user:
        existing_like = db.query(ForumLike).filter(
            ForumLike.post_id == post_id,
            ForumLike.user_id == current_user.id
        ).first()
        is_liked = existing_like is not None

    return {"liked": is_liked, "like_count": post.like_count}


@router.put("/posts/{post_id}/audit")
async def audit_post(
    post_id: int,
    status: str,
    reason: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """教师审批帖子"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    post = db.query(ForumPost).filter(ForumPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")

    old_status = post.audit_status
    post.audit_status = status
    if status == "REJECTED" and reason:
        post.reject_reason = reason
    db.commit()

    # 实时推送 - 通知作者审核结果
    if old_status != status:
        await socket_service.notify_user(
            post.author_id,
            socket_service.socket_events.POST_AUDITED,
            socket_service.event_payloads.post_audited(post.id, status, post.author_id, reason)
        )

        # 添加通知记录
        if status == "APPROVED":
            await NotificationService.notify_post_approved(
                db, post.id, post.author_id, post.title
            )
        elif status == "REJECTED":
            await NotificationService.notify_post_rejected(
                db, post.id, post.author_id, post.title, reason
            )

    return {"message": f"帖子已{ '通过' if status == 'APPROVED' else '驳回' }审核", "reject_reason": reason if status == "REJECTED" else None}


@router.delete("/posts/{post_id}")
async def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除帖子"""
    post = db.query(ForumPost).filter(ForumPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")

    # 学生只能删除自己的帖子
    if current_user.role == "STUDENT":
        if post.author_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权删除他人帖子")
    # 教师只能删除自己班级的帖子
    elif current_user.role == "TEACHER":
        from backend.app.models.models import EduClass
        edu_class = db.query(EduClass).filter(EduClass.id == post.class_id).first()
        if not edu_class or edu_class.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权删除其他班级帖子")
    # 管理员可以删除任何帖子

    # 删除关联的回复
    db.query(ForumReply).filter(ForumReply.post_id == post_id).delete()
    # 删除帖子
    db.delete(post)
    db.commit()

    return {"message": "帖子已删除"}


@router.get("/stats/hot-topics")
def get_hot_topics(
    class_id: Optional[int] = None,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """获取热门话题"""
    return _get_hot_topics(db=db, class_id=class_id, limit=limit)


@router.get("/hot-topics")
def get_hot_topics_compat(
    class_id: Optional[int] = None,
    limit: int = 5,
    db: Session = Depends(get_db)
):
    return _get_hot_topics(db=db, class_id=class_id, limit=limit)


@router.get("/stats/active-users")
def get_active_users(
    class_id: Optional[int] = None,
    limit: int = 5,
    db: Session = Depends(get_db)
):
    """获取活跃用户排行"""
    return _get_active_users(db=db, class_id=class_id, limit=limit)


@router.get("/active-users")
def get_active_users_compat(
    class_id: Optional[int] = None,
    limit: int = 5,
    db: Session = Depends(get_db)
):
    return _get_active_users(db=db, class_id=class_id, limit=limit)


def _get_hot_topics(db: Session, class_id: Optional[int], limit: int):
    from sqlalchemy import func as _func

    q = db.query(
        ForumPost.id,
        ForumPost.title,
        ForumPost.author_id,
        ForumPost.created_at,
        _func.count(ForumReply.id).label("replies")
    ).outerjoin(ForumReply, ForumReply.post_id == ForumPost.id).filter(ForumPost.audit_status == "APPROVED")

    if class_id:
        q = q.filter(ForumPost.class_id == class_id)

    hot_posts = q.group_by(ForumPost.id).order_by(_func.count(ForumReply.id).desc()).limit(limit).all()

    result = []
    for p in hot_posts:
        author = db.query(SysUser).filter(SysUser.id == p.author_id).first()
        result.append({
            "id": p.id,
            "title": p.title,
            "replies": int(p.replies or 0),
            "author": author.real_name if author else "未知",
            "time": p.created_at.strftime("%m-%d") if p.created_at else ""
        })
    return result


def _get_active_users(db: Session, class_id: Optional[int], limit: int):
    posts_query = db.query(
        ForumPost.author_id,
        func.count(ForumPost.id).label("posts")
    ).filter(ForumPost.audit_status == "APPROVED")

    if class_id:
        posts_query = posts_query.filter(ForumPost.class_id == class_id)

    posts_query = posts_query.group_by(ForumPost.author_id).subquery()

    replies_query = db.query(
        ForumReply.author_id,
        func.count(ForumReply.id).label("replies")
    ).join(ForumPost, ForumReply.post_id == ForumPost.id).filter(ForumPost.audit_status == "APPROVED")

    if class_id:
        replies_query = replies_query.filter(ForumPost.class_id == class_id)

    replies_query = replies_query.group_by(ForumReply.author_id).subquery()

    users = db.query(
        SysUser.id,
        SysUser.real_name,
        SysUser.avatar_url,
        func.coalesce(posts_query.c.posts, 0).label("posts"),
        func.coalesce(replies_query.c.replies, 0).label("replies")
    ).outerjoin(posts_query, SysUser.id == posts_query.c.author_id).outerjoin(replies_query, SysUser.id == replies_query.c.author_id).order_by(
        (func.coalesce(posts_query.c.posts, 0) * 2 + func.coalesce(replies_query.c.replies, 0)).desc()
    ).limit(limit).all()

    result = []
    for u in users:
        avatar = (u.avatar_url or "").strip() if getattr(u, "avatar_url", None) else ""
        if not avatar:
            avatar = f"https://api.dicebear.com/7.x/avataaars/svg?seed={u.real_name}"
        result.append({
            "id": u.id,
            "name": u.real_name,
            "posts": int(u.posts or 0),
            "replies": int(u.replies or 0),
            "avatar": avatar
        })

    return result


# ==================== 用户表情包接口 ====================
class StickerPackageCreate(BaseModel):
    name: str
    icon: Optional[str] = "📦"


class StickerCreate(BaseModel):
    package_id: int
    name: str
    url: str


class StickerPackageResponse(BaseModel):
    id: int
    name: str
    icon: str
    stickers: list


class UserStickerConfigResponse(BaseModel):
    packages: list


@router.get("/sticker-config", response_model=UserStickerConfigResponse)
def get_sticker_config(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取用户表情包配置"""
    packages = db.query(UserStickerPackage).filter(
        UserStickerPackage.user_id == current_user.id
    ).order_by(UserStickerPackage.created_at.desc()).all()

    result = []
    for pkg in packages:
        stickers = db.query(UserSticker).filter(
            UserSticker.package_id == pkg.id
        ).order_by(UserSticker.created_at.desc()).all()
        result.append({
            "id": pkg.id,
            "name": pkg.name,
            "icon": pkg.icon,
            "stickers": [
                {"id": s.id, "name": s.name, "url": s.url}
                for s in stickers
            ]
        })

    return {"packages": result}


@router.post("/sticker-packages", response_model=dict)
def create_sticker_package(
    data: StickerPackageCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """创建表情包分组"""
    pkg = UserStickerPackage(
        user_id=current_user.id,
        name=data.name,
        icon=data.icon
    )
    if _is_sqlite(db):
        pkg.id = _next_id(db, UserStickerPackage)
    db.add(pkg)
    db.commit()
    db.refresh(pkg)
    return {"id": pkg.id, "name": pkg.name, "icon": pkg.icon, "stickers": []}


@router.delete("/sticker-packages/{package_id}")
def delete_sticker_package(
    package_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除表情包分组"""
    pkg = db.query(UserStickerPackage).filter(
        UserStickerPackage.id == package_id,
        UserStickerPackage.user_id == current_user.id
    ).first()
    if not pkg:
        raise HTTPException(status_code=404, detail="分组不存在")

    # 删除分组下的所有表情
    db.query(UserSticker).filter(UserSticker.package_id == package_id).delete()
    db.delete(pkg)
    db.commit()
    return {"message": "分组已删除"}


@router.post("/stickers", response_model=dict)
def add_sticker(
    data: StickerCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """添加表情包图片（URL方式，图片通过CDN上传）"""
    # 验证分组归属
    pkg = db.query(UserStickerPackage).filter(
        UserStickerPackage.id == data.package_id,
        UserStickerPackage.user_id == current_user.id
    ).first()
    if not pkg:
        raise HTTPException(status_code=404, detail="分组不存在")

    sticker = UserSticker(
        user_id=current_user.id,
        package_id=data.package_id,
        name=data.name,
        url=data.url
    )
    if _is_sqlite(db):
        sticker.id = _next_id(db, UserSticker)
    db.add(sticker)
    db.commit()
    db.refresh(sticker)
    return {"id": sticker.id, "name": sticker.name, "url": sticker.url}


@router.delete("/stickers/{sticker_id}")
def delete_sticker(
    sticker_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除表情包图片"""
    sticker = db.query(UserSticker).filter(
        UserSticker.id == sticker_id,
        UserSticker.user_id == current_user.id
    ).first()
    if not sticker:
        raise HTTPException(status_code=404, detail="表情不存在")

    db.delete(sticker)
    db.commit()
    return {"message": "表情已删除"}
