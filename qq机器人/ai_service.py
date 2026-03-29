"""
国内大模型AI对话服务
支持：豆包(火山引擎)、讯飞星火、阿里通义千问、智谱AI
"""
import asyncio
import json
import logging as std_logging
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import aiohttp

_log = std_logging.getLogger(__name__)


class AIServiceBase(ABC):
    """AI服务基类"""

    @abstractmethod
    async def chat(self, message: str, context: Optional[Dict] = None) -> str:
        """
        发送对话请求并返回回复

        Args:
            message: 用户消息
            context: 对话上下文（可选）

        Returns:
            AI回复内容
        """
        pass


class DoubaoService(AIServiceBase):
    """豆包（火山引擎）AI服务"""

    def __init__(self, api_key: str, model: str = "doubao-pro-4k"):
        self.api_key = api_key
        self.model = model
        self.endpoint = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"

    async def chat(self, message: str, context: Optional[Dict] = None) -> str:
        """调用豆包API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # 构建消息
        messages = []
        if context and "history" in context:
            messages.extend(context["history"])
        messages.append({"role": "user", "content": message})

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 500,
            "temperature": 0.7
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.endpoint,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        return result["choices"][0]["message"]["content"]
                    else:
                        error = await resp.text()
                        _log.error(f"豆包API错误: {resp.status} - {error}")
                        return "抱歉，AI服务暂时不可用，请稍后再试。"
        except Exception as e:
            _log.error(f"豆包API异常: {e}")
            return "抱歉，AI服务暂时不可用。"


class XunfeiService(AIServiceBase):
    """讯飞星火AI服务"""

    def __init__(self, app_id: str, api_key: str, api_secret: str, domain: str = "generalv4"):
        self.app_id = app_id
        self.api_key = api_key
        self.api_secret = api_secret
        self.domain = domain
        # 讯飞使用鉴权URL
        self.endpoint = "wss://spark-api.xf-yun.com/v4.0/chat"

    async def chat(self, message: str, context: Optional[Dict] = None) -> str:
        """调用讯飞星火API - 使用REST API简化版"""
        # 简化实现：使用HTTP API
        import base64
        import hmac
        import hashlib
        from datetime import datetime
        from urllib.parse import urlparse, urlencode
        import time

        # 生成鉴权URL
        now = datetime.utcnow()
        date = now.strftime("%a, %d %b %Y %H:%M:%S GMT")

        # 简化：直接使用API Key（需要根据实际API调整）
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "header": {
                "app_id": self.app_id
            },
            "parameter": {
                "chat": {
                    "domain": self.domain,
                    "temperature": 0.5,
                    "max_tokens": 500
                }
            },
            "payload": {
                "message": {
                    "text": [
                        {"role": "user", "content": message}
                    ]
                }
            }
        }

        try:
            # 讯飞实际使用WebSocket，这里简化处理
            # 实际部署时需要根据讯飞最新API调整
            _log.warning("讯飞服务需要配置WebSocket连接")
            return "抱歉，讯飞服务暂未完善，请使用其他AI服务。"
        except Exception as e:
            _log.error(f"讯飞API异常: {e}")
            return "抱歉，AI服务暂时不可用。"


class QwenService(AIServiceBase):
    """阿里通义千问AI服务"""

    def __init__(self, api_key: str, model: str = "qwen-turbo"):
        self.api_key = api_key
        self.model = model
        self.endpoint = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

    async def chat(self, message: str, context: Optional[Dict] = None) -> str:
        """调用通义千问API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        messages = []
        if context and "history" in context:
            messages.extend(context["history"])
        messages.append({"role": "user", "content": message})

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 500,
            "temperature": 0.7
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.endpoint,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        return result["choices"][0]["message"]["content"]
                    else:
                        error = await resp.text()
                        _log.error(f"通义API错误: {resp.status} - {error}")
                        return "抱歉，AI服务暂时不可用，请稍后再试。"
        except Exception as e:
            _log.error(f"通义API异常: {e}")
            return "抱歉，AI服务暂时不可用。"


class ZhipuService(AIServiceBase):
    """智谱AI (GLM) 服务"""

    def __init__(self, api_key: str, model: str = "glm-4-flash"):
        self.api_key = api_key
        self.model = model
        self.endpoint = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

    async def chat(self, message: str, context: Optional[Dict] = None) -> str:
        """调用智谱AI API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        messages = []
        if context and "history" in context:
            messages.extend(context["history"])
        messages.append({"role": "user", "content": message})

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 500,
            "temperature": 0.7
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.endpoint,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        return result["choices"][0]["message"]["content"]
                    else:
                        error = await resp.text()
                        _log.error(f"智谱API错误: {resp.status} - {error}")
                        return "抱歉，AI服务暂时不可用，请稍后再试。"
        except Exception as e:
            _log.error(f"智谱API异常: {e}")
            return "抱歉，AI服务暂时不可用。"


class AIChatManager:
    """AI对话管理器"""

    def __init__(self):
        self.service: Optional[AIServiceBase] = None
        self.enabled = False
        self._cooldowns: Dict[str, float] = {}  # 用户冷却时间
        self.cooldown_seconds = 10  # 同一用户10秒内只能触发一次AI

    def init_from_config(self, config: Dict) -> bool:
        """
        从配置初始化AI服务

        Args:
            config: 配置字典，需包含 ai_provider, api_key 等

        Returns:
            是否初始化成功
        """
        provider = config.get("ai_provider", "").lower()
        api_key = config.get("api_key", "").strip()

        if not api_key:
            _log.info("未配置AI API Key")
            return False

        try:
            if provider == "doubao" or provider == "volcengine":
                model = config.get("ai_model", "doubao-pro-4k")
                self.service = DoubaoService(api_key, model)
                self.enabled = True
                _log.info(f"AI服务已启用: 豆包 ({model})")
                return True

            elif provider == "xunfei":
                app_id = config.get("ai_app_id", "")
                api_secret = config.get("ai_api_secret", "")
                if app_id and api_secret:
                    self.service = XunfeiService(app_id, api_key, api_secret)
                    self.enabled = True
                    _log.info("AI服务已启用: 讯飞星火")
                    return True

            elif provider == "qwen" or provider == "aliyun":
                model = config.get("ai_model", "qwen-turbo")
                self.service = QwenService(api_key, model)
                self.enabled = True
                _log.info(f"AI服务已启用: 通义千问 ({model})")
                return True

            elif provider == "zhipu" or provider == "glm" or provider == "智谱":
                model = config.get("ai_model", "glm-4-flash")
                self.service = ZhipuService(api_key, model)
                self.enabled = True
                _log.info(f"AI服务已启用: 智谱AI ({model})")
                return True

            else:
                # 默认尝试豆包
                model = config.get("ai_model", "doubao-pro-4k")
                self.service = DoubaoService(api_key, model)
                self.enabled = True
                _log.info(f"AI服务已启用: 豆包 ({model})")
                return True

        except Exception as e:
            _log.error(f"AI服务初始化失败: {e}")
            return False

    def is_cooldown(self, user_id: str) -> bool:
        """检查用户是否在冷却中"""
        now = asyncio.get_event_loop().time()
        last_time = self._cooldowns.get(user_id, 0)
        if now - last_time < self.cooldown_seconds:
            return True
        self._cooldowns[user_id] = now
        return False

    async def get_reply(self, message: str, user_id: str = "", context: Optional[Dict] = None) -> Optional[str]:
        """
        获取AI回复

        Args:
            message: 用户消息
            user_id: 用户ID（用于冷却控制）
            context: 对话上下文

        Returns:
            AI回复，如果不可用返回None
        """
        if not self.enabled or not self.service:
            return None

        # 检查冷却
        if user_id and self.is_cooldown(user_id):
            return None

        try:
            reply = await self.service.chat(message, context)
            return reply
        except Exception as e:
            _log.error(f"AI对话异常: {e}")
            return None


# 全局AI管理器实例
ai_manager = AIChatManager()


def get_ai_service(config: Dict) -> AIChatManager:
    """
    获取AI服务管理器（从配置初始化）

    Args:
        config: 配置字典

    Returns:
        AIChatManager实例
    """
    if not ai_manager.enabled:
        ai_manager.init_from_config(config)
    return ai_manager
