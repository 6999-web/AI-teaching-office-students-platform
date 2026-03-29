"""
QQ 机器人消息推送服务
用于主动向已绑定的QQ群发送通知
"""
import asyncio
import logging
from typing import Optional, List
from sqlalchemy.orm import Session
from backend.app.models.models import QQRobotConfig, QQGroupBinding, QQNotificationRule

logger = logging.getLogger(__name__)


class QQMessagePusher:
    """QQ消息推送器"""

    def __init__(self, app_id: str, app_token: str):
        self.app_id = app_id
        self.app_token = app_token
        self._client = None

    async def _get_client(self):
        """获取或创建botpy客户端"""
        if self._client is not None:
            return self._client

        import botpy
        from botpy.http import BotHttp

        intents = botpy.Intents(
            public_guild_messages=True,
            guilds=True
        )

        # 创建临时客户端
        self._client = botpy.Client(intents=intents)
        self._client.api = BotHttp(timeout=10)
        token_str = f"Bot {self.app_id}.{self.app_token}"
        await self._client.api.login(token_str)

        return self._client

    async def close(self):
        """关闭客户端"""
        if self._client and hasattr(self._client.api, 'close'):
            await self._client.api.close()
            self._client = None

    async def send_message_to_channel(
        self,
        channel_id: str,
        content: str,
        msg_type: int = 1
    ) -> bool:
        """
        发送消息到QQ频道的子频道

        Args:
            channel_id: 子频道ID
            content: 消息内容
            msg_type: 消息类型，默认1为文本

        Returns:
            是否发送成功
        """
        try:
            client = await self._get_client()
            result = await client.api.post_message(
                channel_id=channel_id,
                message={
                    "msg_type": msg_type,
                    "content": {
                        "text": content
                    }
                }
            )
            logger.info(f"消息发送成功到频道 {channel_id}: {content[:50]}...")
            return True
        except Exception as e:
            logger.error(f"发送消息到频道 {channel_id} 失败: {e}")
            return False

    async def send_message_to_group(
        self,
        group_id: str,
        content: str
    ) -> bool:
        """
        发送消息到QQ群

        Args:
            group_id: QQ群号
            content: 消息内容

        Returns:
            是否发送成功
        """
        try:
            client = await self._get_client()
            # 使用 QQ 群消息发送 API
            result = await client.api.post_group_message(
                group_id=group_id,
                message={
                    "msg_type": 1,  # 文本消息
                    "content": {
                        "text": content
                    }
                }
            )
            logger.info(f"消息发送成功到QQ群 {group_id}: {content[:50]}...")
            return True
        except Exception as e:
            logger.error(f"发送消息到QQ群 {group_id} 失败: {e}")
            return False

    async def send_to_bound_groups(
        self,
        db: Session,
        content: str,
        course_id: Optional[int] = None
    ) -> dict:
        """
        向已绑定的群发送消息

        Args:
            db: 数据库会话
            content: 消息内容
            course_id: 可选，按课程ID筛选群

        Returns:
            发送结果统计
        """
        # 获取机器人配置
        config = db.query(QQRobotConfig).first()
        if not config or not config.app_id or not config.app_token:
            logger.warning("机器人未配置，无法发送消息")
            return {"success": 0, "failed": 0}

        # 获取绑定的群
        query = db.query(QQGroupBinding)
        if course_id:
            query = query.filter(QQGroupBinding.course_id == course_id)
        groups = query.all()

        if not groups:
            logger.info("没有绑定的群")
            return {"success": 0, "failed": 0}

        # 创建推送器并发送
        pusher = QQMessagePusher(config.app_id, config.app_token)
        success_count = 0
        failed_count = 0

        try:
            for group in groups:
                group_type = getattr(group, 'group_type', 'group')
                if group_type == 'channel':
                    # QQ频道
                    result = await pusher.send_message_to_channel(
                        channel_id=group.group_id,
                        content=content
                    )
                else:
                    # QQ群
                    result = await pusher.send_message_to_group(
                        group_id=group.group_id,
                        content=content
                    )
                if result:
                    success_count += 1
                else:
                    failed_count += 1
        finally:
            await pusher.close()

        logger.info(f"群发消息完成: 成功 {success_count}, 失败 {failed_count}")
        return {"success": success_count, "failed": failed_count}

    async def notify_new_resource(
        self,
        db: Session,
        course_name: str,
        resource_title: str,
        uploader_name: str
    ) -> dict:
        """
        通知新资料上传

        Args:
            db: 数据库会话
            course_name: 课程名称
            resource_title: 资源标题
            uploader_name: 上传者姓名

        Returns:
            发送结果统计
        """
        # 获取通知规则
        rule = db.query(QQNotificationRule).first()
        if not rule or not rule.new_resource_alert:
            logger.info("新资料提醒已关闭")
            return {"success": 0, "failed": 0}

        # 构建通知内容
        template = rule.template_content or "【{课程名称}】{学生姓名}上传了新资料: {资源标题}"
        content = template.format(
            课程名称=course_name,
            学生姓名=uploader_name,
            资源标题=resource_title
        )

        # @相关教师
        if rule.mention_teacher:
            content = f"@全体成员 {content}"

        return await self.send_to_bound_groups(db, content)


# 全局推送器缓存
_pusher_cache = {}


def get_pusher(app_id: str, app_token: str) -> QQMessagePusher:
    """获取推送器实例（带缓存）"""
    cache_key = f"{app_id}:{app_token}"
    if cache_key not in _pusher_cache:
        _pusher_cache[cache_key] = QQMessagePusher(app_id, app_token)
    return _pusher_cache[cache_key]


def clear_pusher_cache():
    """清空推送器缓存"""
    _pusher_cache.clear()
