"""
通知服务
提供通知创建和推送方法
"""
from typing import Optional
from datetime import datetime
import json

from sqlalchemy.orm import Session

from backend.app.models.models import Notification, SysUser, EduClassStudent, EduClass, DefenseTeamApplication, DefenseSchedule


# 通知类型枚举
class NotificationType:
    # 答辩相关
    DEFENSE_APPLICATION_APPROVED = "DEFENSE_APPLICATION_APPROVED"  # 答辩申请通过
    DEFENSE_APPLICATION_REJECTED = "DEFENSE_APPLICATION_REJECTED"  # 答辩申请驳回
    DEFENSE_GROUP_ASSIGNED = "DEFENSE_GROUP_ASSIGNED"  # 被安排到答辩小组
    NEW_DEFENSE_SCHEDULE = "NEW_DEFENSE_SCHEDULE"  # 班级新答辩安排
    PPT_SUBMISSION_REMINDER = "PPT_SUBMISSION_REMINDER"  # PPT提交提醒
    # 论坛相关
    POST_APPROVED = "POST_APPROVED"  # 帖子审核通过
    POST_REJECTED = "POST_REJECTED"  # 帖子审核驳回
    POST_REPLY = "POST_REPLY"  # 有人回复帖子
    POST_LIKED = "POST_LIKED"  # 有人点赞帖子
    # 资源相关
    WORK_APPROVED = "WORK_APPROVED"  # 资源审核通过
    WORK_REJECTED = "WORK_REJECTED"  # 资源审核驳回


class NotificationService:
    """通知服务类"""

    @staticmethod
    async def create_notification(
        db: Session,
        user_id: int,
        notification_type: str,
        title: str,
        content: str,
        related_id: Optional[int] = None,
        related_type: Optional[str] = None
    ) -> Optional[Notification]:
        """
        创建通知并通过Socket.IO推送

        Args:
            db: 数据库会话
            user_id: 通知接收用户ID
            notification_type: 通知类型
            title: 通知标题
            content: 通知内容
            related_id: 关联ID（如申请ID、安排ID等）
            related_type: 关联类型（如 defense_application, defense_schedule 等）

        Returns:
            创建的通知对象，失败时返回None
        """
        print(f"创建通知: user_id={user_id}, type={notification_type}, title={title}")
        try:
            notification = Notification(
                user_id=user_id,
                type=notification_type,
                title=title,
                content=content,
                related_id=related_id,
                related_type=related_type,
                is_read=False,
                created_at=datetime.now()
            )
            db.add(notification)
            db.commit()
            db.refresh(notification)
            print(f"通知已保存: id={notification.id}")
        except Exception as e:
            print(f"通知保存失败，回滚: {e}")
            db.rollback()
            return None

        # 通过Socket.IO实时推送
        try:
            from backend.app import socket_service
            from backend.app.socket_service import SocketEvents, EventPayloads

            await socket_service.notify_user(
                user_id,
                SocketEvents.NOTIFICATION,
                EventPayloads.notification(
                    user_id,
                    notification.title,
                    notification.content,
                    "info"
                )
            )
            print(f"通知已推送: user_id={user_id}, title={notification.title}")
        except Exception as e:
            print(f"通知推送失败: {e}")

        return notification

    @staticmethod
    async def notify_defense_application_approved(
        db: Session,
        application: DefenseTeamApplication
    ) -> None:
        """通知申请通过"""
        title = "答辩申请已通过"
        content = f"您的答辩申请「{application.work_title}」已通过审批"
        await NotificationService.create_notification(
            db=db,
            user_id=application.applicant_id,
            notification_type=NotificationType.DEFENSE_APPLICATION_APPROVED,
            title=title,
            content=content,
            related_id=application.id,
            related_type="defense_application"
        )

    @staticmethod
    async def notify_defense_application_rejected(
        db: Session,
        application: DefenseTeamApplication,
        rejection_reason: Optional[str] = None
    ) -> None:
        """通知申请驳回"""
        reason_text = f"，驳回原因：{rejection_reason}" if rejection_reason else ""
        title = "答辩申请已驳回"
        content = f"您的答辩申请「{application.work_title}」已被驳回{reason_text}"
        await NotificationService.create_notification(
            db=db,
            user_id=application.applicant_id,
            notification_type=NotificationType.DEFENSE_APPLICATION_REJECTED,
            title=title,
            content=content,
            related_id=application.id,
            related_type="defense_application"
        )

    @staticmethod
    async def notify_defense_group_assigned(
        db: Session,
        user_id: int,
        team_id: int,
        work_title: str = ""
    ) -> None:
        """通知被安排到答辩小组"""
        title = "已安排答辩小组"
        content = f"您已被安排参加答辩「{work_title}」，请做好准备"
        await NotificationService.create_notification(
            db=db,
            user_id=user_id,
            notification_type=NotificationType.DEFENSE_GROUP_ASSIGNED,
            title=title,
            content=content,
            related_id=team_id,
            related_type="defense_team"
        )

    @staticmethod
    async def notify_new_defense_schedule(
        db: Session,
        class_id: int,
        schedule: DefenseSchedule
    ) -> None:
        """通知班级新答辩安排"""
        # 获取班级所有学生
        student_ids = db.query(EduClassStudent.student_id).filter(
            EduClassStudent.class_id == class_id
        ).all()
        student_ids = [s[0] for s in student_ids]

        title = "新答辩安排发布"
        content = f"班级发布了新答辩安排「{schedule.title}」，请及时查看"
        defense_date = schedule.defense_date.strftime("%Y年%m月%d日") if schedule.defense_date else "待定"

        for student_id in student_ids:
            await NotificationService.create_notification(
                db=db,
                user_id=student_id,
                notification_type=NotificationType.NEW_DEFENSE_SCHEDULE,
                title=title,
                content=f"{content}，答辩日期：{defense_date}",
                related_id=schedule.id,
                related_type="defense_schedule"
            )

    @staticmethod
    async def notify_post_approved(db: Session, post_id: int, author_id: int, post_title: str) -> None:
        """通知帖子审核通过"""
        title = "帖子审核通过"
        content = f"您的帖子「{post_title}」已通过审核"
        await NotificationService.create_notification(
            db=db,
            user_id=author_id,
            notification_type=NotificationType.POST_APPROVED,
            title=title,
            content=content,
            related_id=post_id,
            related_type="forum_post"
        )

    @staticmethod
    async def notify_post_rejected(db: Session, post_id: int, author_id: int, post_title: str, reason: str = None) -> None:
        """通知帖子审核驳回"""
        reason_text = f"，驳回原因：{reason}" if reason else ""
        title = "帖子审核驳回"
        content = f"您的帖子「{post_title}」已被驳回{reason_text}"
        await NotificationService.create_notification(
            db=db,
            user_id=author_id,
            notification_type=NotificationType.POST_REJECTED,
            title=title,
            content=content,
            related_id=post_id,
            related_type="forum_post"
        )

    @staticmethod
    async def notify_post_reply(db: Session, post_id: int, post_author_id: int, replier_name: str, post_title: str) -> None:
        """通知帖子有新回复"""
        title = "收到新回复"
        content = f"{replier_name} 回复了您的帖子「{post_title}」"
        await NotificationService.create_notification(
            db=db,
            user_id=post_author_id,
            notification_type=NotificationType.POST_REPLY,
            title=title,
            content=content,
            related_id=post_id,
            related_type="forum_post"
        )

    @staticmethod
    async def notify_post_liked(db: Session, post_id: int, post_author_id: int, liker_name: str, post_title: str) -> None:
        """通知帖子被点赞"""
        title = "收到点赞"
        content = f"{liker_name} 点赞了您的帖子「{post_title}」"
        await NotificationService.create_notification(
            db=db,
            user_id=post_author_id,
            notification_type=NotificationType.POST_LIKED,
            title=title,
            content=content,
            related_id=post_id,
            related_type="forum_post"
        )

    @staticmethod
    async def notify_work_approved(db: Session, work_id: int, uploader_id: int, work_title: str) -> None:
        """通知资源审核通过"""
        title = "作品审核通过"
        content = f"您的作品「{work_title}」已通过审核"
        await NotificationService.create_notification(
            db=db,
            user_id=uploader_id,
            notification_type=NotificationType.WORK_APPROVED,
            title=title,
            content=content,
            related_id=work_id,
            related_type="resource"
        )

    @staticmethod
    async def notify_work_rejected(db: Session, work_id: int, uploader_id: int, work_title: str, reason: str = None) -> None:
        """通知资源审核驳回"""
        reason_text = f"，驳回原因：{reason}" if reason else ""
        title = "作品审核驳回"
        content = f"您的作品「{work_title}」已被驳回{reason_text}"
        await NotificationService.create_notification(
            db=db,
            user_id=uploader_id,
            notification_type=NotificationType.WORK_REJECTED,
            title=title,
            content=content,
            related_id=work_id,
            related_type="resource"
        )

    @staticmethod
    async def notify_ppt_submission_reminder(
        db: Session,
        user_id: int,
        team_id: int,
        work_title: str,
        schedule_id: int
    ) -> None:
        """通知组长提交PPT"""
        title = "请提交答辩PPT"
        content = f"您的队伍「{work_title}」尚未提交答辩PPT，请尽快上传"
        await NotificationService.create_notification(
            db=db,
            user_id=user_id,
            notification_type=NotificationType.PPT_SUBMISSION_REMINDER,
            title=title,
            content=content,
            related_id=team_id,
            related_type="defense_team"
        )
