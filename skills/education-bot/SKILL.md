---
name: education-bot
description: 教育平台 QQ 机器人技能 - 提供 AI 资讯推送、备课资料管理、教学问答等功能。用于在教育平台项目中实现智能教学辅助机器人的开发与维护。
---

# 教育平台 QQ 机器人

教育平台智能机器人，基于 botpy 框架开发，提供教学辅助功能。

## 项目结构

```
qq机器人/
├── bot_dev.py          # 机器人主程序
├── config.yaml         # 配置文件
├── ai_service.py       # AI 对话服务
└── bot_manager.py      # 机器人管理（后端调用）
```

## 核心功能

### 1. AI 资讯自动推送

- **定时推送**: 每隔 30 分钟从 `/api/v1/ai-news/latest` 获取最新 AI 资讯
- **推送到群**: 将资讯推送到所有绑定的 QQ 群
- **配置项**: `news_push_interval` (推送间隔，默认 30 分钟)

```python
# 核心函数: fetch_ai_news()
async def fetch_ai_news() -> str:
    """从 API 获取 AI 资讯并格式化"""
    api_base = get_api_base()
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{api_base}/ai-news/latest", timeout=10) as resp:
            # 返回格式化后的资讯列表
```

### 2. 备课资料上传与共享

- **支持格式**: ppt, pptx, doc, docx, pdf, xls, xlsx, txt, md, zip, rar
- **自动保存**: 上传后保存到资源库，类型标记为 `TEACHING_MATERIAL`
- **API 端点**: `POST /api/v1/resources/upload`

```python
# 核心函数: handle_file_upload()
async def handle_file_upload(message, is_group: bool = False) -> str | None:
    """处理群聊/私聊中的文件上传"""
    # 1. 获取附件信息
    # 2. 下载文件到临时目录
    # 3. 调用后端 API 上传保存
    # 4. 返回处理结果
```

### 3. 教学资料更新提醒

- **监听资源库变更**: 当教师上传新资料时自动通知
- **推送范围**: 已绑定群组的所有成员
- **消息模板**: "📢 教学资料更新：{title} 已上传，请查收"

### 4. 智能资源查询

- **触发指令**: `/资料`、`/资料 <关键词>`
- **API 端点**: `GET /api/v1/resources?keyword=xxx`
- **返回格式**: 最多显示 5 条结果

```python
# 核心函数: fetch_resources_from_api()
async def fetch_resources_from_api(keyword: str = "") -> str:
    """查询课程资料"""
```

### 5. 教学问答对话

- **AI 对接**: 支持多种 AI 提供商 (OpenAI, Anthropic, 硅基流动等)
- **上下文管理**: 保持对话上下文
- **fallback**: 无匹配时使用 AI 回复

```python
# 核心函数: get_ai_reply()
async def get_ai_reply(content: str, user_id: str) -> str | None:
    """获取 AI 回复"""
```

## 机器人配置

### config.yaml

```yaml
appid: "你的AppID"
secret: "你的AppSecret"
api_base: "http://127.0.0.1:8000/api/v1"
ai_provider: "siliconflow"  # AI 提供商
api_key: "你的API密钥"
ai_model: "deepseek-ai/DeepSeek-V2-Chat"
news_push_interval: 30  # 资讯推送间隔(分钟)
```

### 环境变量

```bash
export QQBOT_APPID="你的AppID"
export QQBOT_SECRET="你的AppSecret"
```

## API 端点

### 后端 API (FastAPI)

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/qq-robot/internal/commands` | GET | 获取指令配置 |
| `/api/v1/qq-robot/internal/groups` | GET | 获取绑定群组 |
| `/api/v1/qq-robot/internal/skills` | GET | 获取技能配置 |
| `/api/v1/qq-robot/internal/knowledge` | GET | 获取知识库 |
| `/api/v1/qq-robot/internal/log` | POST | 上传日志 |
| `/api/v1/resources` | GET | 查询资源 |
| `/api/v1/resources/upload` | POST | 上传资源 |
| `/api/v1/ai-news/latest` | GET | 获取 AI 资讯 |

## 消息处理流程

```
收到消息
    ↓
清理 @机器人 前缀
    ↓
检查特殊指令 (/资料 /作业 /成绩 /资讯)
    ↓
匹配知识库/技能
    ↓
调用 AI 对话 (fallback)
    ↓
返回回复
```

## 常用指令

| 指令 | 说明 |
|------|------|
| /资料 | 查询全部课程资料 |
| /资料 Python | 按关键词查询 |
| /作业 | 查看最近作业 |
| /成绩 | 查看成绩情况 |
| /资讯 或 /ai | 获取最新 AI 资讯 |

## 部署

### 1. 后端启动

```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 2. 机器人启动

```bash
cd qq机器人
python bot_dev.py
```

### 3. 通过后端管理界面启动

访问 `/qq-robot` 页面，配置 AppID 和 Secret 后点击启动

## 扩展开发

### 添加新指令

在 `bot_dev.py` 的 `match_command()` 或消息处理函数中添加：

```python
if "/新指令" in content_text:
    reply_text = await fetch_xxx_from_api()
    await message.reply(content=reply_text)
```

### 添加新技能

1. 在后端 `qq_robot.py` 添加技能配置到数据库
2. 机器人启动时通过 `fetch_skills_from_api()` 获取
3. 在 `match_command()` 中使用正则或关键词匹配
