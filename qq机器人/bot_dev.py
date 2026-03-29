import botpy
from botpy.message import GroupMessage, Message
from botpy.ext.cog_yaml import read
from botpy import logging
import aiohttp
import asyncio
import os
import itertools
import time

from ai_service import get_ai_service, ai_manager

# 知识库点 4：统一日志框架
_log = logging.get_logger()

# 加载配置文件
test_config = {
    "appid": "替换为你的AppID",
    "secret": "替换为你的AppSecret",
    "api_base": "http://127.0.0.1:8000/api/v1/qq-robot",
    "ai_provider": "",
    "api_key": "",
    "ai_model": ""
}

try:
    test_config = read("config.yaml")
except Exception:
    _log.warning("未找到 config.yaml，可能因为通过后台进程启动")

# 初始化AI服务
ai_enabled = ai_manager.init_from_config(test_config)
if ai_enabled:
    _log.info("AI智能对话已启用")
else:
    _log.info("AI智能对话未启用，将使用预设指令回复")

# 命令缓存
_command_cache = []
_skill_cache = []
_knowledge_cache = []
_groups_cache = []

_msg_seq_counter = itertools.count(int(time.time() * 1000) % 2000002000)

# ==================== Skill 系统 ====================
# Skill 定义：name(名称), keywords(触发关键词), action(处理函数)
# 机器人识别意图后，调用对应 Skill 的 action 函数

SKILLS = [
    {
        "name": "查询资料",
        "keywords": ["资料", "课件", "文档", "下载"],
        "action": lambda ctx: fetch_resources_from_api(ctx.get("keyword", ""))
    },
    {
        "name": "查询作业",
        "keywords": ["作业", "有什么作业", "布置作业"],
        "action": lambda ctx: fetch_homework_from_api()
    },
    {
        "name": "查询成绩",
        "keywords": ["成绩", "分数", "得分", "排名"],
        "action": lambda ctx: fetch_scores_from_api()
    },
    {
        "name": "AI资讯",
        "keywords": ["ai", "资讯", "新闻", "openai", "gpt"],
        "action": lambda ctx: fetch_ai_news()
    },
    {
        "name": "帮助",
        "keywords": ["帮助", "help", "功能", "指令"],
        "action": lambda ctx: """📚 我可以帮你：
🔍 查询资料 - 说"资料"
📝 查询作业 - 说"作业"
📊 查询成绩 - 说"成绩"
🤖 AI资讯 - 说"ai"
📎 上传文件 - 直接发文件给我"""
    },
]


async def match_skill(content: str) -> str | None:
    """
    意图识别：匹配用户消息到对应的 Skill
    返回 Skill 的处理结果，如果没有匹配返回 None
    """
    content_lower = content.lower()

    # 遍历所有 Skill，查找关键词匹配
    for skill in SKILLS:
        for keyword in skill["keywords"]:
            if keyword in content_lower:
                _log.info(f"意图识别匹配 Skill: {skill['name']}")

                # 提取查询关键词
                context = {"keyword": ""}
                if keyword in ["资料", "课件", "文档"]:
                    keyword_idx = content_lower.find(keyword)
                    before = content[:keyword_idx].replace("查询", "").replace("查看", "").strip()
                    after = content[keyword_idx + len(keyword):].replace("有", "").strip()
                    context["keyword"] = f"{before} {after}".strip()

                try:
                    return await skill["action"](context)
                except Exception as e:
                    _log.error(f"Skill执行失败: {skill['name']}, {e}")
                    return None

    return None




def get_robot_api_base() -> str:
    """获取QQ机器人API基础地址"""
    base = test_config.get("api_base", "http://127.0.0.1:8000/api/v1/qq-robot")
    if not base.endswith("/qq-robot"):
        if base.endswith("/api/v1"):
            base = f"{base}/qq-robot"
        else:
            base = "http://127.0.0.1:8000/api/v1/qq-robot"
    return base.rstrip("/")


def get_platform_api_base() -> str:
    """获取平台API基础地址"""
    base = test_config.get("api_base", "http://127.0.0.1:8000/api/v1/qq-robot")
    if "/qq-robot" in base:
        base = base.replace("/qq-robot", "")
    if not base.endswith("/api/v1"):
        base = "http://127.0.0.1:8000/api/v1"
    return base.rstrip("/")


async def safe_reply(message: GroupMessage, content: str):
    for attempt in range(3):
        msg_seq = (next(_msg_seq_counter) % 2000002000) + 1
        try:
            return await message.reply(content=content, msg_seq=msg_seq)
        except Exception as e:
            text = str(e)
            if "消息被去重" in text or "40054005" in text:
                await asyncio.sleep(0.2 * (attempt + 1))
                continue
            raise
    return await message.reply(content=content, msg_seq=(next(_msg_seq_counter) % 2000002000) + 1)


async def fetch_commands_from_api():
    global _command_cache
    api_base = get_robot_api_base()
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{api_base}/internal/commands", timeout=5) as resp:
                if resp.status == 200:
                    commands = await resp.json()
                    _command_cache = commands
                    _log.info(f"从API获取到 {len(commands)} 条指令配置")
                else:
                    _log.warning(f"获取指令配置失败: HTTP {resp.status}")
    except Exception as e:
        _log.warning(f"获取指令配置异常: {e}")


async def fetch_groups_from_api():
    global _groups_cache
    api_base = get_robot_api_base()
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{api_base}/internal/groups", timeout=5) as resp:
                if resp.status == 200:
                    groups = await resp.json()
                    _groups_cache = groups
                    _log.info(f"从API获取到 {len(groups)} 个绑定群")
                else:
                    _log.warning(f"获取群列表失败: HTTP {resp.status}")
    except Exception as e:
        _log.warning(f"获取群列表异常: {e}")


async def fetch_skills_from_api():
    global _skill_cache
    api_base = get_robot_api_base()
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{api_base}/internal/skills", timeout=5) as resp:
                if resp.status == 200:
                    skills = await resp.json()
                    _skill_cache = skills
                    _log.info(f"从API获取到 {len(skills)} 个技能（SKILL.md模式）")
                else:
                    _log.warning(f"获取技能配置失败: HTTP {resp.status}")
    except Exception as e:
        _log.warning(f"获取技能配置异常: {e}")


async def fetch_knowledge_from_api():
    global _knowledge_cache
    api_base = get_robot_api_base()
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{api_base}/internal/knowledge", timeout=5) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    _knowledge_cache = data.get("items", [])
                    _log.info(f"从API获取到 {len(_knowledge_cache)} 条知识库")
                else:
                    _log.warning(f"获取知识库失败: HTTP {resp.status}")
    except Exception as e:
        _log.warning(f"获取知识库异常: {e}")


async def log_to_api(log_type: str, message: str):
    api_base = get_robot_api_base()
    try:
        async with aiohttp.ClientSession() as session:
            await session.post(
                f"{api_base}/internal/log",
                json={"log_type": log_type, "message": message},
                timeout=5
            )
    except Exception as e:
        _log.warning(f"上传日志失败: {e}")


async def get_ai_reply(content: str, user_id: str) -> str | None:
    if not ai_manager.enabled:
        return None
    try:
        reply = await ai_manager.get_reply(content, user_id)
        return reply
    except Exception as e:
        _log.error(f"AI回复异常: {e}")
        return None


async def fetch_resources_from_api(keyword: str = "") -> str:
    api_base = get_platform_api_base()
    fallback_base = get_robot_api_base()
    try:
        async with aiohttp.ClientSession() as session:
            params = {"search": keyword} if keyword else {}
            async with session.get(f"{api_base}/resources", params=params, timeout=10) as resp:
                if resp.status == 200:
                    try:
                        data = await resp.json(content_type=None)
                    except Exception:
                        text = await resp.text()
                        _log.warning(f"获取资料解析失败: {text[:200]}")
                        data = []
                    items = data if isinstance(data, list) else (data.get("items", []) if isinstance(data, dict) else [])
                    if items:
                        lines = ["📚 课程资料列表:"]
                        for i, item in enumerate(items[:5], 1):
                            title = item.get("title", "未命名")
                            resource_type = item.get("resource_type", "")
                            lines.append(f"{i}. {title} ({resource_type})")
                        return "\n".join(lines)
                    return "暂无课程资料"
                _log.warning(f"获取资料失败: HTTP {resp.status}")
            params = {"keyword": keyword} if keyword else {}
            async with session.get(f"{fallback_base}/resources", params=params, timeout=10) as fallback_resp:
                if fallback_resp.status == 200:
                    try:
                        data = await fallback_resp.json(content_type=None)
                    except Exception:
                        text = await fallback_resp.text()
                        _log.warning(f"获取资料解析失败: {text[:200]}")
                        data = []
                    items = data if isinstance(data, list) else (data.get("items", []) if isinstance(data, dict) else [])
                    if items:
                        lines = ["📚 课程资料列表:"]
                        for i, item in enumerate(items[:5], 1):
                            title = item.get("title", "未命名")
                            resource_type = item.get("resource_type", "")
                            lines.append(f"{i}. {title} ({resource_type})")
                        return "\n".join(lines)
                    return "暂无课程资料"
                return "获取资料失败，请稍后重试"
    except Exception as e:
        _log.warning(f"获取资料失败: {e}")
        return "获取资料失败"


async def fetch_homework_from_api() -> str:
    api_base = get_platform_api_base()
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{api_base}/resources?resource_type=HOMEWORK", timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    items = data if isinstance(data, list) else (data.get("items", []) if isinstance(data, dict) else [])
                    if items:
                        lines = ["📝 最近作业:"]
                        for i, item in enumerate(items[:3], 1):
                            title = item.get("title", "未命名")
                            created_at = item.get("created_at", "")[:10]
                            lines.append(f"{i}. {title} (布置于 {created_at})")
                        return "\n".join(lines)
                    return "暂无作业（系统暂无作业记录）"
                return "获取作业失败"
    except Exception as e:
        _log.warning(f"获取作业失败: {e}")
        return "获取作业失败"


async def fetch_scores_from_api(user_id: str = "") -> str:
    api_base = get_platform_api_base()
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{api_base}/scores/records/1", timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    records = data if isinstance(data, list) else (data.get("records", []) if isinstance(data, dict) else [])
                    if records:
                        lines = ["📊 成绩情况:"]
                        for i, record in enumerate(records[:3], 1):
                            total = record.get("computed_total", 0)
                            name = record.get("student_name", "同学")
                            lines.append(f"{i}. {name}: {total}分")
                        return "\n".join(lines)
                    return "暂无成绩记录"
                elif resp.status in (401, 403):
                    return "请登录平台后查看成绩"
                return "获取成绩失败"
    except Exception as e:
        _log.warning(f"获取成绩失败: {e}")
        return "获取成绩失败，请联系老师"


async def fetch_ai_news() -> str:
    api_base = get_platform_api_base()
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{api_base}/ai-news/latest", timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    news_list = data.get("news", []) if isinstance(data, dict) else data
                    if news_list:
                        lines = ["🤖 最新AI资讯:"]
                        for i, news in enumerate(news_list[:5], 1):
                            title = news.get("title", "无标题")
                            source = news.get("source", "")
                            lines.append(f"{i}. {title}")
                            if source:
                                lines[-1] += f" ({source})"
                        return "\n".join(lines)
                    return "暂无AI资讯"
                return "获取资讯失败"
    except Exception as e:
        _log.warning(f"获取AI资讯失败: {e}")
        return "获取AI资讯失败"


async def handle_file_upload(message, is_group: bool = False) -> str | None:
    """处理文件上传"""
    attachments = getattr(message, 'attachments', None)
    if not attachments or len(attachments) == 0:
        return None

    _log.info(f"收到文件上传，数量: {len(attachments)}")

    allowed_extensions = ['.ppt', '.pptx', '.doc', '.docx', '.pdf', '.xls', '.xlsx', '.txt', '.md', '.zip', '.rar', '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.mp4', '.webm', '.avi']

    uploaded_files = []
    failed_files = []

    for att in attachments:
        filename = att.get('filename', 'unknown')
        file_id = att.get('id', '')

        ext = '.' + filename.split('.')[-1].lower() if '.' in filename else ''
        if ext not in allowed_extensions:
            _log.warning(f"不支持的文件类型: {filename}")
            failed_files.append(f"{filename} (不支持的类型)")
            continue

        try:
            file_url = att.get('url', '')
            if not file_url:
                continue

            api_base = get_robot_api_base()

            async with aiohttp.ClientSession() as session:
                async with session.get(file_url, timeout=aiohttp.ClientTimeout(total=60)) as resp:
                    if resp.status == 200:
                        file_content = await resp.read()

                        import tempfile
                        temp_dir = tempfile.gettempdir()
                        file_path = os.path.join(temp_dir, f"upload_{int(time.time())}_{filename}")

                        with open(file_path, 'wb') as f:
                            f.write(file_content)

                        # 调用后端API保存
                        resource_type = "REFERENCE"
                        if ext in [".ppt", ".pptx", ".pdf"]:
                            resource_type = "SLIDE"
                        elif ext in [".doc", ".docx"]:
                            resource_type = "LESSON_PLAN"
                        elif ext in [".mp4", ".webm", ".avi"]:
                            resource_type = "VIDEO"
                        elif ext in [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"]:
                            resource_type = "OTHER"

                        group_id = getattr(message, "group_id", None) or getattr(message, "channel_id", None) or getattr(message, "guild_id", None)

                        form_data = aiohttp.FormData()
                        form_data.add_field('file', open(file_path, 'rb'), filename=filename)
                        form_data.add_field('title', filename.split('.')[0])
                        form_data.add_field('resource_type', resource_type)
                        form_data.add_field('description', '来自QQ机器人上传')
                        if group_id:
                            form_data.add_field('group_id', str(group_id))

                        upload_url = f"{api_base}/internal/resource-upload"
                        async with session.post(upload_url, data=form_data, timeout=aiohttp.ClientTimeout(total=60)) as upload_resp:
                            if upload_resp.status in (200, 201):
                                uploaded_files.append(filename)
                                _log.info(f"文件上传成功: {filename}")
                            else:
                                failed_files.append(f"{filename} (上传失败)")
                                _log.warning(f"文件上传失败: {filename}, status: {upload_resp.status}")

                        try:
                            os.remove(file_path)
                        except:
                            pass
                    else:
                        failed_files.append(f"{filename} (下载失败)")
                        _log.warning(f"文件下载失败: {filename}, status: {resp.status}")
        except Exception as e:
            _log.error(f"处理文件异常: {e}")
            failed_files.append(f"{filename} (处理异常)")

    if uploaded_files or failed_files:
        lines = ["📎 已收到上传的文件:"]
        for f in uploaded_files:
            lines.append(f"✅ {f}")
        for f in failed_files:
            lines.append(f"❌ {f}")
        if uploaded_files:
            lines.append("")
            lines.append("文件已保存到资源库，教师会尽快审核。")
        return "\n".join(lines)

    return None


def match_command(content: str) -> str | None:
    import re
    content_lower = content.lower().strip()

    # 匹配技能
    sorted_skills = sorted(_skill_cache, key=lambda x: x.get("priority", 0), reverse=True)

    for skill in sorted_skills:
        pattern = skill.get("command_pattern", "")
        if pattern:
            try:
                if re.search(pattern, content_lower):
                    _log.info(f"正则匹配技能: {skill.get('name')}")
                    return skill.get("prompt", "")
            except re.error:
                pass

        keyword = skill.get("command_keyword", "").lower()
        if keyword and keyword in content_lower:
            _log.info(f"关键词匹配技能: {skill.get('name')}")
            return skill.get("prompt", "")

    # 搜索知识库
    for item in _knowledge_cache:
        question = item.get("question", "").lower()
        keywords = item.get("keywords", "").lower().split(",") if item.get("keywords") else []

        if question and question in content_lower:
            return item.get("answer", "")

        for kw in keywords:
            if kw.strip() and kw.strip() in content_lower:
                return item.get("answer", "")

    if "备课" in content or "教案" in content:
        return "老师您好，最新的飞书备课资料已经更新，请注意查看群通知哦！"

    return None


class EducationBot(botpy.Client):
    async def on_ready(self):
        _log.info(f"机器人「{self.robot.name}」准备就绪!")

        await fetch_commands_from_api()
        await fetch_groups_from_api()
        await fetch_skills_from_api()
        await fetch_knowledge_from_api()

        async def refresh_commands():
            while True:
                await asyncio.sleep(300)
                await fetch_commands_from_api()
                await fetch_groups_from_api()
                await fetch_skills_from_api()
                await fetch_knowledge_from_api()

        asyncio.create_task(refresh_commands())

        # 启动定时任务
        asyncio.create_task(self._schedule_tasks())

        try:
            guilds = await self.api.me_guilds()
            _log.info(f"已加入的频道数量: {len(guilds)}")
            for guild in guilds:
                _log.info(f"获取频道: {guild.name} (ID: {guild.id})")
                channels = await self.api.get_channels(guild_id=guild.id)
                _log.info(f"频道 {guild.name} 下的子频道: {[c.name for c in channels]}")
                members = await self.api.get_guild_members(guild_id=guild.id)
                _log.info(f"频道 {guild.name} 下的成员数: {len(members)}")
        except Exception as e:
            _log.error(f"拉取频道/成员信息失败: {e}")

        # 启动定时任务

    async def _schedule_tasks(self):
        """定时任务：推送AI资讯和教学资料更新提醒"""
        import aiohttp

        # 获取推送间隔配置（默认30分钟）
        push_interval = test_config.get("news_push_interval", 30) * 60

        # 上一次推送的资讯ID集合
        last_news_ids = set()

        while True:
            try:
                await asyncio.sleep(push_interval)

                # 1. 获取最新AI资讯
                api_base = get_platform_api_base()
                async with aiohttp.ClientSession() as session:
                    try:
                        async with session.get(f"{api_base}/ai-news/latest", timeout=10) as resp:
                            if resp.status == 200:
                                data = await resp.json()
                                news_list = data.get("news", []) if isinstance(data, dict) else data
                                if news_list:
                                    # 检查是否有新资讯
                                    current_ids = {news.get("id") or news.get("title") for news in news_list}
                                    new_ids = current_ids - last_news_ids

                                    if new_ids:
                                        # 格式化资讯
                                        lines = ["🤖 AI资讯快讯:"]
                                        for i, news in enumerate(news_list[:5], 1):
                                            title = news.get("title", "无标题")
                                            source = news.get("source", "")
                                            lines.append(f"{i}. {title}")
                                            if source:
                                                lines[-1] += f" ({source})"

                                        news_content = "\n".join(lines)

                                        # 推送到所有绑定群
                                        await self._push_to_groups(news_content)
                                        last_news_ids = current_ids
                                        _log.info(f"已推送 {len(new_ids)} 条新AI资讯")
                    except Exception as e:
                        _log.warning(f"获取AI资讯失败: {e}")

                    # 2. 检查教学资料更新
                    try:
                        async with session.get(f"{api_base}/resources?limit=1&order=desc", timeout=10) as resp:
                            if resp.status == 200:
                                data = await resp.json()
                                items = data if isinstance(data, list) else (data.get("items", []) if isinstance(data, dict) else [])
                                if items:
                                    latest = items[0]
                                    title = latest.get("title", "")
                                    resource_type = latest.get("resource_type", "")
                                    if resource_type == "TEACHING_MATERIAL":
                                        _log.debug(f"最新资料: {title}")
                    except Exception as e:
                        _log.warning(f"检查资料更新失败: {e}")

            except asyncio.CancelledError:
                break
            except Exception as e:
                _log.error(f"定时任务异常: {e}")
                await asyncio.sleep(60)

    async def _push_to_groups(self, content: str):
        """推送消息到所有绑定群"""
        api_base = get_robot_api_base()
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{api_base}/internal/groups", timeout=5) as resp:
                    if resp.status == 200:
                        groups = await resp.json()
                        for group in groups:
                            group_id = group.get("group_id")
                            group_type = group.get("group_type", "group")

                            if group_type == "channel":
                                # 频道消息
                                try:
                                    await self.api.post_message(
                                        channel_id=group_id,
                                        message={"msg_type": 1, "content": {"text": content}}
                                    )
                                except Exception as e:
                                    _log.warning(f"推送频道失败: {group_id}, {e}")
                            else:
                                # 群消息
                                try:
                                    await self.api.post_group_message(
                                        group_id=group_id,
                                        message={"msg_type": 1, "content": {"text": content}}
                                    )
                                except Exception as e:
                                    _log.warning(f"推送群失败: {group_id}, {e}")
        except Exception as e:
            _log.error(f"获取群列表失败: {e}")

    async def on_at_message_create(self, message: Message):
        _log.info(f"收到来自 {message.author.username} 的消息: {message.content}")
        await log_to_api("info", f"收到消息 from {message.author.username}: {message.content[:50]}")

        # 检查文件上传
        file_reply = await handle_file_upload(message, is_group=False)
        if file_reply:
            reply_content = f"<@{message.author.id}> {file_reply}"
            await message.reply(content=reply_content)
            await log_to_api("info", f"文件上传处理完成")
            return

        # 清理消息内容，去掉@机器人的部分
        content_text = message.content
        # 去掉@机器人的ID (格式: <@!xxx> 或 <@xxx>)
        import re
        content_text = re.sub(r'<@!?[0-9]+>', '', content_text).strip()
        content_lower = content_text.lower()
        
        # 如果清理后为空，检查是否有文件
        if not content_text:
            # 检查文件上传
            file_reply = await handle_file_upload(message, is_group=True)
            if file_reply:
                await safe_reply(message, file_reply)
                await log_to_api("info", "文件上传处理完成")
                return
            # 空消息+无文件，提示用户
            await safe_reply(message, "你好！请输入你想问的问题，或者使用指令：/资料 /作业 /成绩 /资讯")
            return
        
        # 检查特殊指令

        if "/资料" in content_text or "资料" in content_lower:
            keyword = content_text.replace("/资料", "").replace("/资料", "").strip()
            reply_text = await fetch_resources_from_api(keyword)
            reply_content = f"<@{message.author.id}> {reply_text}"
            await message.reply(content=reply_content)
            await log_to_api("info", f"资料查询: {keyword or '全部'}")
            return

        if "/作业" in content_text or "作业" in content_lower:
            reply_text = await fetch_homework_from_api()
            reply_content = f"<@{message.author.id}> {reply_text}"
            await message.reply(content=reply_content)
            await log_to_api("info", "作业查询")
            return

        if "/成绩" in content_text or "成绩" in content_lower:
            reply_text = await fetch_scores_from_api(message.author.id)
            reply_content = f"<@{message.author.id}> {reply_text}"
            await message.reply(content=reply_content)
            await log_to_api("info", "成绩查询")
            return

        if "/资讯" in content_text or "资讯" in content_lower or "ai" in content_lower:
            reply_text = await fetch_ai_news()
            reply_content = f"<@{message.author.id}> {reply_text}"
            await message.reply(content=reply_content)
            await log_to_api("info", "AI资讯查询")
            return

        reply_text = match_command(message.content)

        if reply_text:
            reply_content = f"<@{message.author.id}> {reply_text}"
            await message.reply(content=reply_content)
            await log_to_api("info", f"指令匹配成功，回复: {reply_text[:30]}")
        elif "成员清单" in message.content:
            await message.reply(content="正在获取，可在日志中查看请求详情。")
            await log_to_api("info", "收到成员清单查询请求")
        else:
            ai_reply = await get_ai_reply(message.content, message.author.id)
            if ai_reply:
                reply_content = f"<@{message.author.id}> {ai_reply}"
                await safe_reply(message, reply_content)
                await log_to_api("info", f"AI回复: {ai_reply[:30]}")
            else:
                await safe_reply(message, f"收到了你的消息：{message.content}\n可用指令：/资料 /作业 /成绩 /资讯 或输入「帮助」查看更多")

    async def on_group_at_message_create(self, message: GroupMessage):
        _log.info(f"收到来自QQ群聊 {message.author.member_openid} 的消息: {message.content}")
        await log_to_api("info", f"收到群消息: {message.content[:50]}")

        # 检查文件上传
        file_reply = await handle_file_upload(message, is_group=True)
        if file_reply:
            await safe_reply(message, file_reply)
            await log_to_api("info", f"文件上传处理完成")
            return

        # 清理消息内容，去掉@机器人的部分
        content_text = message.content
        # 去掉@机器人的ID (格式: <@!xxx> 或 <@xxx>)
        import re
        content_text = re.sub(r'<@!?[0-9]+>', '', content_text).strip()
        content_lower = content_text.lower()
        
        # 如果清理后为空，检查是否有文件
        if not content_text:
            # 检查文件上传
            file_reply = await handle_file_upload(message, is_group=True)
            if file_reply:
                await safe_reply(message, file_reply)
                await log_to_api("info", "文件上传处理完成")
                return
            # 空消息+无文件，提示用户
            await safe_reply(message, "你好！请输入你想问的问题，或者使用指令：/资料 /作业 /成绩 /资讯")
            return
        
        # 检查特殊指令

        if "/资料" in content_text or "资料" in content_lower:
            keyword = content_text.replace("/资料", "").replace("/资料", "").strip()
            reply_text = await fetch_resources_from_api(keyword)
            await safe_reply(message, reply_text)
            await log_to_api("info", f"资料查询: {keyword or '全部'}")
            return

        if "/作业" in content_text or "作业" in content_lower:
            reply_text = await fetch_homework_from_api()
            await safe_reply(message, reply_text)
            await log_to_api("info", "作业查询")
            return

        if "/成绩" in content_text or "成绩" in content_lower:
            reply_text = await fetch_scores_from_api()
            await safe_reply(message, reply_text)
            await log_to_api("info", "成绩查询")
            return

        if "/资讯" in content_text or "资讯" in content_lower or "ai" in content_lower:
            reply_text = await fetch_ai_news()
            await safe_reply(message, reply_text)
            await log_to_api("info", "AI资讯查询")
            return

        # 1. 精确指令匹配（优先级最高）
        if "/资料" in content_text:
            keyword = content_text.replace("/资料", "").strip()
            reply_text = await fetch_resources_from_api(keyword)
            await safe_reply(message, reply_text)
            await log_to_api("info", f"资料查询: {keyword or '全部'}")
            return

        if "/作业" in content_text:
            reply_text = await fetch_homework_from_api()
            await safe_reply(message, reply_text)
            await log_to_api("info", "作业查询")
            return

        if "/成绩" in content_text:
            reply_text = await fetch_scores_from_api()
            await safe_reply(message, reply_text)
            await log_to_api("info", "成绩查询")
            return

        if "/资讯" in content_text or "ai" in content_lower:
            reply_text = await fetch_ai_news()
            await safe_reply(message, reply_text)
            await log_to_api("info", "AI资讯查询")
            return

        # 2. Skill 意图识别匹配
        skill_reply = await match_skill(content_text)
        if skill_reply:
            await safe_reply(message, skill_reply)
            await log_to_api("info", f"Skill匹配成功")
            return

        # 3. 知识库匹配
        reply_text = match_command(message.content)

        if reply_text:
            await safe_reply(message, reply_text)
            await log_to_api("info", f"群聊指令匹配成功，回复: {reply_text[:30]}")
        elif "成员清单" in message.content:
            await safe_reply(message, "获取QQ群成员相关请检查相关API权限或看管理后台~")
            await log_to_api("info", "收到群成员清单查询请求")
        else:
            # 4. AI 对话（最后 fallback）
            user_id = getattr(message.author, 'member_openid', '') or getattr(message.author, 'id', '')
            ai_reply = await get_ai_reply(message.content, user_id)
            if ai_reply:
                await safe_reply(message, ai_reply)
                await log_to_api("info", f"群聊AI回复: {ai_reply[:30]}")
            else:
                await safe_reply(message, f"收到了你的群消息：{message.content}\n可用指令：/资料 /作业 /成绩 /资讯 或输入「帮助」查看指令")

if __name__ == "__main__":
    intents = botpy.Intents(
        public_guild_messages=True,
        public_messages=True,
        guilds=True,
        guild_members=True
    )

    import os
    app_id = os.environ.get("QQBOT_APPID")
    secret = os.environ.get("QQBOT_SECRET")

    if not app_id or not secret:
        try:
            test_config = read("config.yaml")
            app_id = test_config.get("appid")
            secret = test_config.get("secret")
        except Exception:
            _log.warning("未找到环境变量或config.yaml凭证")

    if not app_id or not secret:
        _log.error("缺少 AppID 或 Secret，无法启动机器人")
        exit(1)

    client = EducationBot(intents=intents, is_sandbox=True)
    client.run(appid=app_id, secret=secret)
