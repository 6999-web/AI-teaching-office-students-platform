---
name: qq-robot-assistant
description: QQ 机器人助手 - 通过调用教育平台的 QQ 机器人服务，实现 AI 资讯推送、群消息通知、消息群发等功能。用于在需要向学生或教师群发送通知、获取最新资讯等场景。
---

# QQ 机器人助手

教育平台配套的 QQ 机器人服务，提供消息推送、AI 资讯获取等功能。

## 功能

### 1. 推送消息到 QQ 群

向已绑定的 QQ 群发送通知消息。

```python
# API 调用
POST /api/v1/qq-robot/push-message
Content-Type: application/json

{
    "content": "明天有考试，请同学们准备好",
    "group_id": "123456789"  # 可选，不填则发送到所有绑定群
}
```

**响应示例：**
```json
{
    "message": "推送完成",
    "success": 5,
    "failed": 0
}
```

### 2. 获取 AI 最新资讯

获取最新的 AI 行业资讯。

```python
# API 调用
GET /api/v1/ai-news/latest
```

**响应示例：**
```json
{
    "news": [
        {
            "title": "OpenAI 发布 GPT-5",
            "source": "OpenAI",
            "url": "https://...",
            "published_at": "2026-03-12"
        }
    ]
}
```

### 3. 查询绑定群列表

获取已绑定到系统的 QQ 群。

```python
# API 调用
GET /api/v1/qq-robot/groups
```

### 4. 群发消息（教学提醒）

批量发送通知到所有绑定群，适用于：
- 课程安排通知
- 作业截止提醒
- 考试通知
- 资料更新提醒

```python
# 示例：发送课程通知
import requests

def send_course_notification(message: str):
    response = requests.post(
        "http://127.0.0.1:8000/api/v1/qq-robot/push-message",
        json={"content": message}
    )
    return response.json()
```

## 使用场景

### 场景 1：自动推送 AI 资讯

当有新的 AI 资讯时，自动推送到所有学生群：

```python
# 获取资讯后推送
news = get_latest_ai_news()
if news:
    message = "🤖 最新AI资讯:\n" + "\n".join([
        f"{i+1}. {n['title']}" for i, n in enumerate(news[:5])
    ])
    push_to_all_groups(message)
```

### 场景 2：教学资料更新通知

教师上传新资料后，自动通知学生：

```python
def notify_resource_update(course_name: str, resource_title: str):
    message = f"📢 {course_name} 更新了教学资料：{resource_title}"
    push_to_all_groups(message)
```

### 场景 3：定时作业提醒

```python
def send_homework_reminder():
    message = "📝 作业提醒：本周作业将于明天截止，请同学们抓紧完成！"
    push_to_all_groups(message)
```

## 配置

### 机器人配置

| 配置项 | 说明 |
|--------|------|
| appid | QQ 机器人 AppID |
| secret | QQ 机器人密钥 |
| api_base | 后端 API 地址 |
| news_push_interval | AI 资讯推送间隔(分钟) |

### 绑定群

在管理后台 `/qq-robot` 页面绑定群后，群 ID 会存储在数据库中，推送时会自动发送到所有绑定群。

## 注意事项

1. **频率限制**：QQ 机器人有消息发送频率限制，批量推送时需适当间隔
2. **群类型**：支持 QQ 群和 QQ 频道两种类型
3. **权限**：机器人需要已在对应群中才能发送消息
4. **认证**：推送消息接口需要教师账号登录认证
