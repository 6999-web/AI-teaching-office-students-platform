"""
飞书 Webhook 接收与通知推送服务
用于接收飞书云空间的资料更新事件并推送到QQ群
"""
import logging
from fastapi import APIRouter, Request, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from backend.app.models.models import get_db, QQRobotConfig, QQGroupBinding, QQNotificationRule
from backend.app.qq_pusher import QQMessagePusher

router = APIRouter(prefix="/feishu", tags=["飞书通知"])
logger = logging.getLogger(__name__)


# ==================== 飞书 Webhook 接收 ====================

class FeishuWebhookPayload(BaseModel):
    """飞书 Webhook 事件载荷"""
    event: str
    file_name: Optional[str] = None
    file_url: Optional[str] = None
    operator: Optional[str] = None
    course_id: Optional[int] = None


@router.post("/webhook")
async def receive_feishu_webhook(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    接收飞书云空间的 Webhook 回调
    当有资料上传或更新时，飞书会调用此接口
    """
    try:
        payload = await request.json()
        logger.info(f"收到飞书 Webhook: {payload}")

        # 获取事件类型
        event_type = payload.get("type", "file_updated")

        # 获取事件详情
        event_data = payload.get("data", {})

        # 提取关键信息
        file_name = event_data.get("file_name", "未知文件")
        file_url = event_data.get("file_url", "")
        operator = event_data.get("operator", "未知用户")
        course_id = event_data.get("course_id")

        # 检查机器人是否启用
        config = db.query(QQRobotConfig).first()
        if not config or not config.enabled:
            logger.warning("机器人未启用，跳过通知")
            return {"code": 0, "message": "robot disabled"}

        # 获取通知规则
        rule = db.query(QQNotificationRule).first()
        if not rule:
            rule = QQNotificationRule(
                new_resource_alert=True,
                update_alert=True,
                mention_teacher=True,
                template_content="【{课程名称}】{学生姓名}上传了新资料: {资源标题}"
            )

        # 判断是否需要发送通知
        should_notify = False
        if event_type == "file_created" and rule.new_resource_alert:
            should_notify = True
        elif event_type == "file_updated" and rule.update_alert:
            should_notify = True

        if not should_notify:
            logger.info("根据规则不需要发送通知")
            return {"code": 0, "message": "notification skipped by rule"}

        # 获取课程名称（如果有course_id）
        course_name = "课程资料"
        if course_id:
            from backend.app.models.models import EduCourse
            course = db.query(EduCourse).filter(EduCourse.id == course_id).first()
            if course:
                course_name = course.name

        # 构建通知内容
        template = rule.template_content or "【{课程名称}】{学生姓名}上传了新资料: {资源标题}"

        if event_type == "file_created":
            content = template.format(
                课程名称=course_name,
                学生姓名=operator,
                资源标题=file_name
            )
        else:
            content = template.format(
                课程名称=course_name,
                学生姓名=operator,
                资源标题=f"{file_name}(已更新)"
            )

        # @相关教师
        if rule.mention_teacher:
            content = f"@全体成员 {content}"

        # 发送通知到QQ群
        pusher = QQMessagePusher(config.app_id, config.app_token)
        try:
            result = await pusher.send_to_bound_groups(db, content, course_id)
            logger.info(f"飞书通知推送结果: {result}")
        finally:
            await pusher.close()

        return {"code": 0, "message": "success", "result": result}

    except Exception as e:
        logger.error(f"处理飞书 Webhook 失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 手动触发通知接口 ====================

class ManualNotifyRequest(BaseModel):
    course_id: Optional[int] = None
    course_name: str = "课程资料"
    resource_title: str
    uploader_name: str
    notify_type: str = "new"  # new 或 update


@router.post("/notify")
async def manual_notify(
    request: ManualNotifyRequest,
    db: Session = Depends(get_db)
):
    """
    手动触发通知（用于测试或管理员主动推送）
    """
    config = db.query(QQRobotConfig).first()
    if not config or not config.enabled:
        raise HTTPException(status_code=400, detail="机器人未启用")

    rule = db.query(QQNotificationRule).first()
    if not rule or not rule.new_resource_alert:
        raise HTTPException(status_code=400, detail="通知已关闭")

    # 构建通知内容
    template = rule.template_content or "【{课程名称}】{学生姓名}上传了新资料: {资源标题}"

    if request.notify_type == "update":
        resource_title = f"{request.resource_title}(已更新)"
    else:
        resource_title = request.resource_title

    content = template.format(
        课程名称=request.course_name,
        学生姓名=request.uploader_name,
        资源标题=resource_title
    )

    if rule.mention_teacher:
        content = f"@全体成员 {content}"

    # 发送通知
    pusher = QQMessagePusher(config.app_id, config.app_token)
    try:
        result = await pusher.send_to_bound_groups(db, content, request.course_id)
    finally:
        await pusher.close()

    return {"code": 0, "message": "success", "result": result}


# ==================== 飞书绑定配置 ====================

class FeishuBindRequest(BaseModel):
    webhook_url: str
    secret: Optional[str] = None
    enabled: bool = True


@router.post("/bind")
def bind_feishu(
    request: FeishuBindRequest,
    db: Session = Depends(get_db)
):
    """
    配置飞书 Webhook 地址
    在飞书开放平台配置云空间事件的回调地址
    """
    # 这里可以存储到数据库，目前先返回成功
    logger.info(f"配置飞书 Webhook: {request.webhook_url[:50]}...")
    return {"code": 0, "message": "配置成功"}
