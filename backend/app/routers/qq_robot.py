from fastapi import APIRouter, Depends, HTTPException, Body, UploadFile, File, Form
from sqlalchemy import func
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Any
from datetime import datetime
from backend.app.models.models import (
    SysUser, QQRobotConfig, QQGroupBinding, QQNotificationRule, QQCommand, QQBotLog, ResProjectWork, EduClass, get_db,
    Skill, SkillReference, KnowledgeCategory, KnowledgeItem
)
from backend.app.routers.auth import get_current_user, get_current_user_optional
from backend.app.config import UPLOAD_DIR, MAX_FILE_SIZE
import yaml
from pathlib import Path

def _load_default_bot_config() -> dict:
    """从 config.yaml 加载默认机器人配置"""
    config_path = Path(__file__).resolve().parents[2] / "qq机器人" / "config.yaml"
    default_config = {
        "app_id": "",
        "app_token": "",
        "encryption_key": "",
        "name": "AI课程助手"
    }
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                yaml_config = yaml.safe_load(f)
                if yaml_config:
                    default_config["app_id"] = yaml_config.get("appid", "")
                    default_config["app_token"] = yaml_config.get("token", "")
                    default_config["encryption_key"] = yaml_config.get("secret", "")
                    default_config["name"] = yaml_config.get("name", "AI课程助手")
        except Exception:
            pass
    return default_config

# ==================== 内部接口 Pydantic 模型 ====================
# 必须放在路由之前定义
class InternalCommandResponse(BaseModel):
    command_keyword: str
    response_content: str
    is_auto_reply: bool
    is_help: bool


class InternalGroupInfo(BaseModel):
    group_id: str
    group_name: str


class InternalSkillResponse(BaseModel):
    """技能内部响应 - 模仿 OpenClaw SKILL.md"""
    id: int
    name: str
    description: str
    emoji: str
    prompt: str
    command_keyword: str
    command_pattern: str


class InternalKnowledgeItem(BaseModel):
    id: int
    question: str
    answer: str
    keywords: str


class InternalKnowledgeResponse(BaseModel):
    items: List[InternalKnowledgeItem]


class InternalLogRequest(BaseModel):
    log_type: str
    message: str


router = APIRouter(prefix="", tags=["QQ机器人"])

def _is_sqlite(db: Session) -> bool:
    return getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"


def _next_id(db: Session, model) -> int:
    current = db.query(func.max(model.id)).scalar()
    return (current or 0) + 1


# ==================== Pydantic Models ====================
class RobotConfigCreate(BaseModel):
    name: Optional[str] = None
    app_id: Optional[str] = None
    app_token: Optional[str] = None  # 为空时保留旧密码
    encryption_key: Optional[str] = None  # 为空时保留旧密码
    enabled: Optional[bool] = False


def _mask_sensitive(value: str) -> str:
    """隐藏敏感信息，返回星号掩码"""
    if not value:
        return ""
    if len(value) <= 4:
        return "****"
    return value[:2] + "****" + value[-2:]


class RobotConfigResponse(BaseModel):
    id: int
    name: str
    app_id: str
    app_token: str
    encryption_key: str
    enabled: bool
    created_at: datetime
    updated_at: datetime
    has_password: bool = False  # 是否已设置密码
    
    class Config:
        from_attributes = True
    
    # 自定义返回数据，隐藏敏感信息
    def __init__(self, **data):
        super().__init__(**data)
        # 判断是否已设置密码
        self.has_password = bool(data.get('app_token') or data.get('encryption_key'))
        # 隐藏敏感信息显示
        if data.get('app_token'):
            self.app_token = _mask_sensitive(data['app_token'])
        if data.get('encryption_key'):
            self.encryption_key = _mask_sensitive(data['encryption_key'])


class GroupBindRequest(BaseModel):
    group_id: str
    group_name: str
    group_type: Optional[str] = "group"  # group=QQ群, channel=QQ频道
    course_id: Optional[int] = None


class GroupBindingResponse(BaseModel):
    id: int
    group_id: str
    group_name: str
    course_id: Optional[int]
    bound_at: datetime
    
    class Config:
        from_attributes = True


class LiveChannelInfo(BaseModel):
    id: str
    name: str

class LiveGuildInfo(BaseModel):
    id: str
    name: str
    channels: List[LiveChannelInfo]



class NotificationRuleResponse(BaseModel):
    id: int
    new_resource_alert: bool
    update_alert: bool
    mention_teacher: bool
    template_content: str
    
    class Config:
        from_attributes = True


class NotificationRuleUpdate(BaseModel):
    new_resource_alert: bool
    update_alert: bool
    mention_teacher: bool
    template_content: str


class CommandCreate(BaseModel):
    command_keyword: str
    response_content: str
    is_auto_reply: bool = False
    is_help: bool = False


class CommandResponse(BaseModel):
    id: int
    command_keyword: str
    response_content: str
    is_auto_reply: bool
    is_help: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class BotStatusResponse(BaseModel):
    is_online: bool
    last_heartbeat: Optional[datetime]
    message_count: int
    error_count: int


class BotLogResponse(BaseModel):
    id: int
    log_type: str
    message: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ==================== 机器人配置接口 ====================
@router.get("/config", response_model=RobotConfigResponse)
def get_config(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取机器人配置"""
    config = db.query(QQRobotConfig).first()
    if not config:
        # 从 config.yaml 加载默认配置
        default_cfg = _load_default_bot_config()
        config = QQRobotConfig(
            name=default_cfg.get("name", "AI课程助手"),
            app_id=default_cfg.get("app_id", ""),
            app_token=default_cfg.get("app_token", ""),
            encryption_key=default_cfg.get("encryption_key", ""),
            enabled=False
        )
        if _is_sqlite(db):
            config.id = _next_id(db, QQRobotConfig)
        db.add(config)
        db.commit()
        db.refresh(config)
    return config


@router.put("/config", response_model=RobotConfigResponse)
def save_config(
    config_data: RobotConfigCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """保存机器人配置"""
    config = db.query(QQRobotConfig).first()
    if not config:
        config = QQRobotConfig()
        if _is_sqlite(db):
            config.id = _next_id(db, QQRobotConfig)
        db.add(config)

    # 只更新非空字段，保留旧密码
    if config_data.name is not None:
        config.name = config_data.name
    if config_data.app_id is not None:
        config.app_id = config_data.app_id
    if config_data.app_token is not None and config_data.app_token.strip():
        config.app_token = config_data.app_token
    if config_data.encryption_key is not None and config_data.encryption_key.strip():
        config.encryption_key = config_data.encryption_key
    if config_data.enabled is not None:
        config.enabled = config_data.enabled
    config.updated_at = datetime.now()

    db.commit()
    db.refresh(config)
    
    # 状态更新后启动或停止机器人
    from backend.app.bot_manager import bot_manager
    if config.enabled and config.app_id and config.app_token:
        bot_manager.start_bot(config.app_id, config.app_token)
    else:
        bot_manager.stop_bot()

    return config


@router.get("/status", response_model=BotStatusResponse)
def get_status(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取机器人运行状态"""
    config = db.query(QQRobotConfig).first()

    from backend.app.bot_manager import bot_manager
    is_online = bot_manager.get_bot_status()

    # 模拟状态（实际应根据机器人连接状态）
    message_count = db.query(QQBotLog).filter(QQBotLog.log_type == "info").count()
    error_count = db.query(QQBotLog).filter(QQBotLog.log_type == "error").count()

    return {
        "is_online": is_online,
        "last_heartbeat": config.updated_at if config else None,
        "message_count": message_count,
        "error_count": error_count
    }


# ==================== 群绑定接口 ====================
@router.get("/groups", response_model=List[GroupBindingResponse])
def get_groups(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取已绑定的QQ群列表"""
    groups = db.query(QQGroupBinding).all()
    return groups


@router.get("/live-channels", response_model=List[LiveGuildInfo])
async def get_live_channels(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """通过机器人 SDK 获取真实加入的频道列表和子频道"""
    config = db.query(QQRobotConfig).first()
    if not config or not config.app_id or not config.app_token:
        raise HTTPException(status_code=400, detail="机器人未配置或未启用")
    if not config.enabled:
        raise HTTPException(status_code=400, detail="机器人未启用")

    try:
        from botpy.http import BotHttp, Route
        from botpy.robot import Token
    except ImportError:
        raise HTTPException(status_code=500, detail="QQ机器人SDK未正确安装")

    try:
        http_client = BotHttp(timeout=5)
        token = Token(app_id=config.app_id, secret=config.app_token)
        await http_client.login(token)

        try:
            guilds_data = await http_client.request(Route("GET", "/users/@me/guilds"))

            live_guilds = []
            for guild in guilds_data or []:
                try:
                    channels_data = await http_client.request(
                        Route("GET", "/guilds/{guild_id}/channels", guild_id=guild["id"])
                    )
                    live_channels = [
                        LiveChannelInfo(id=ch["id"], name=ch.get("name", "未命名频道"))
                        for ch in (channels_data or [])
                    ]
                    live_guilds.append(LiveGuildInfo(
                        id=guild["id"],
                        name=guild.get("name", "未命名社区"),
                        channels=live_channels
                    ))
                except Exception:
                    live_guilds.append(LiveGuildInfo(id=guild["id"], name=guild.get("name", "未命名社区"), channels=[]))

            return live_guilds
        finally:
            if hasattr(http_client, "close"):
                await http_client.close()

    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=f"QQ机器人鉴权失败: {str(e)}")
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"无法从QQ服务器获取频道列表: {str(e)}")


class LiveGroupInfo(BaseModel):
    id: str
    name: str


@router.get("/live-groups", response_model=List[LiveGroupInfo])
async def get_live_groups(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """通过机器人 SDK 获取已加入的QQ群列表"""
    config = db.query(QQRobotConfig).first()
    if not config or not config.app_id or not config.app_token:
        raise HTTPException(status_code=400, detail="机器人未配置或未启用")
    if not config.enabled:
        raise HTTPException(status_code=400, detail="机器人未启用")

    try:
        from botpy.http import BotHttp, Route
        from botpy.robot import Token
    except ImportError:
        raise HTTPException(status_code=500, detail="QQ机器人SDK未正确安装")

    try:
        http_client = BotHttp(timeout=5)
        token = Token(app_id=config.app_id, secret=config.app_token)
        await http_client.login(token)

        try:
            groups_data = await http_client.request(Route("GET", "/v1/groups"))

            live_groups = []
            if groups_data and isinstance(groups_data, dict):
                items = groups_data.get("data", []) or groups_data.get("items", [])
            elif groups_data:
                items = groups_data if isinstance(groups_data, list) else []
            else:
                items = []

            for group in items:
                live_groups.append(LiveGroupInfo(
                    id=group.get("id", ""),
                    name=group.get("name", "未命名群")
                ))

            return live_groups
        finally:
            if hasattr(http_client, "close"):
                await http_client.close()

    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=f"QQ机器人鉴权失败: {str(e)}")
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"无法从QQ服务器获取群列表: {str(e)}")


@router.post("/groups/bind", response_model=GroupBindingResponse)
def bind_group(
    bind_data: GroupBindRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """绑定QQ群"""
    # 检查是否已绑定
    existing = db.query(QQGroupBinding).filter(QQGroupBinding.group_id == bind_data.group_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="该群已绑定")

    group = QQGroupBinding(
        group_id=bind_data.group_id,
        group_name=bind_data.group_name,
        group_type=bind_data.group_type or "group",
        course_id=bind_data.course_id
    )
    if _is_sqlite(db):
        group.id = _next_id(db, QQGroupBinding)
    db.add(group)
    db.commit()
    db.refresh(group)

    # 记录日志
    log = QQBotLog(log_type="info", message=f"绑定群聊: {bind_data.group_name}({bind_data.group_id})")
    if _is_sqlite(db):
        log.id = _next_id(db, QQBotLog)
    db.add(log)
    db.commit()

    return group


@router.post("/groups/unbind")
def unbind_group(
    group_id: str,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """解绑QQ群"""
    group = db.query(QQGroupBinding).filter(QQGroupBinding.group_id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="群绑定不存在")

    group_name = group.group_name
    db.delete(group)

    # 记录日志
    log = QQBotLog(log_type="info", message=f"解绑群聊: {group_name}({group_id})")
    if _is_sqlite(db):
        log.id = _next_id(db, QQBotLog)
    db.add(log)
    db.commit()

    return {"message": "解绑成功"}


# ==================== 通知规则接口 ====================
@router.get("/notification-rules", response_model=NotificationRuleResponse)
def get_notification_rules(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取通知规则"""
    rule = db.query(QQNotificationRule).first()
    if not rule:
        rule = QQNotificationRule(
            new_resource_alert=True,
            update_alert=True,
            mention_teacher=True,
            template_content="【{课程名称}】{学生姓名}上传了新资料: {资源标题}"
        )
        if _is_sqlite(db):
            rule.id = _next_id(db, QQNotificationRule)
        db.add(rule)
        db.commit()
        db.refresh(rule)
    return rule


@router.put("/notification-rules", response_model=NotificationRuleResponse)
def save_notification_rules(
    rule_data: NotificationRuleUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """保存通知规则"""
    rule = db.query(QQNotificationRule).first()
    if not rule:
        rule = QQNotificationRule()
        if _is_sqlite(db):
            rule.id = _next_id(db, QQNotificationRule)
        db.add(rule)

    rule.new_resource_alert = rule_data.new_resource_alert
    rule.update_alert = rule_data.update_alert
    rule.mention_teacher = rule_data.mention_teacher
    rule.template_content = rule_data.template_content
    rule.updated_at = datetime.now()

    db.commit()
    db.refresh(rule)
    return rule


# ==================== 指令配置接口 ====================
@router.get("/commands", response_model=List[CommandResponse])
def get_commands(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取指令列表"""
    commands = db.query(QQCommand).all()
    return commands


@router.put("/commands")
def save_commands(
    commands_data: List[CommandCreate],
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """保存指令配置"""
    # 删除旧指令
    db.query(QQCommand).delete()

    # 添加新指令
    for idx, cmd in enumerate(commands_data, start=1):
        command = QQCommand(
            command_keyword=cmd.command_keyword,
            response_content=cmd.response_content,
            is_auto_reply=cmd.is_auto_reply,
            is_help=cmd.is_help
        )
        if _is_sqlite(db):
            command.id = idx
        db.add(command)

    db.commit()

    # 记录日志
    log = QQBotLog(log_type="info", message=f"更新了{len(commands_data)}条指令配置")
    if _is_sqlite(db):
        log.id = _next_id(db, QQBotLog)
    db.add(log)
    db.commit()

    return {"message": "保存成功"}


# ==================== 运行日志接口 ====================
@router.get("/logs", response_model=List[BotLogResponse])
def get_logs(
    log_type: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取运行日志"""
    query = db.query(QQBotLog).order_by(QQBotLog.created_at.desc())

    if log_type:
        query = query.filter(QQBotLog.log_type == log_type)

    logs = query.limit(limit).all()
    return logs


# ==================== 机器人内部接口（无认证） ====================
@router.get("/internal/commands", response_model=List[InternalCommandResponse])
def get_commands_internal(
    db: Session = Depends(get_db)
):
    """
    机器人内部获取指令列表（无需认证）
    用于机器人进程定期拉取最新指令配置
    """
    commands = db.query(QQCommand).filter(QQCommand.is_auto_reply == True).all()
    return [
        InternalCommandResponse(
            command_keyword=cmd.command_keyword,
            response_content=cmd.response_content,
            is_auto_reply=cmd.is_auto_reply,
            is_help=cmd.is_help
        )
        for cmd in commands
    ]


@router.get("/internal/groups", response_model=List[InternalGroupInfo])
def get_groups_internal(
    db: Session = Depends(get_db)
):
    """机器人内部获取已绑定的群列表"""
    groups = db.query(QQGroupBinding).all()
    return [InternalGroupInfo(group_id=g.group_id, group_name=g.group_name) for g in groups]


@router.get("/internal/skills", response_model=List[InternalSkillResponse])
def get_skills_internal(
    db: Session = Depends(get_db)
):
    """
    机器人内部获取技能（无需认证）
    用于机器人进程获取技能提示词（SKILL.md 模式）
    模仿 OpenClaw：技能 = 提示词包
    """
    skills = db.query(Skill).filter(Skill.enabled == True).order_by(Skill.priority.desc()).all()
    return [
        InternalSkillResponse(
            id=skill.id,
            name=skill.name,
            description=skill.description or "",
            emoji=skill.emoji or "",
            prompt=skill.prompt or "",
            command_keyword=skill.command_keyword or "",
            command_pattern=skill.command_pattern or ""
        )
        for skill in skills
    ]


@router.get("/internal/knowledge", response_model=InternalKnowledgeResponse)
def get_knowledge_internal(
    db: Session = Depends(get_db)
):
    """
    机器人内部获取知识库（无需认证）
    用于机器人进程进行本地搜索
    """
    items = db.query(KnowledgeItem).filter(KnowledgeItem.enabled == True).all()
    return InternalKnowledgeResponse(
        items=[
            InternalKnowledgeItem(
                id=item.id,
                question=item.question or "",
                answer=item.answer or "",
                keywords=item.keywords or ""
            )
            for item in items
        ]
    )


@router.post("/internal/log")
def add_log_internal(
    payload: Optional[InternalLogRequest] = Body(None),
    log_type: Optional[str] = None,
    message: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """机器人内部添加日志"""
    resolved_log_type = payload.log_type if payload else log_type
    resolved_message = payload.message if payload else message
    if not resolved_log_type or not resolved_message:
        raise HTTPException(status_code=400, detail="log_type 和 message 为必填")

    log = QQBotLog(log_type=resolved_log_type, message=resolved_message)
    if _is_sqlite(db):
        log.id = _next_id(db, QQBotLog)
    db.add(log)
    db.commit()
    return {"message": "ok"}


@router.get("/resources")
def get_resources_compat(
    keyword: Optional[str] = None,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    query = db.query(ResProjectWork).filter(ResProjectWork.audit_status == "APPROVED")
    if keyword:
        query = query.filter(ResProjectWork.title.contains(keyword))
    items = query.order_by(ResProjectWork.created_at.desc()).limit(limit).all()
    return [
        {
            "id": res.id,
            "title": res.title,
            "resource_type": res.resource_type,
            "created_at": res.created_at
        }
        for res in items
    ]


@router.post("/internal/resource-upload")
async def upload_resource_internal(
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    resource_type: Optional[str] = Form(None),
    class_id: Optional[int] = Form(None),
    group_id: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file:
        raise HTTPException(status_code=400, detail="缺少文件")

    filename = file.filename or "未命名文件"
    final_title = title or Path(filename).stem

    target_class = None
    if class_id:
        target_class = db.query(EduClass).filter(EduClass.id == class_id).first()
    if not target_class and group_id:
        binding = db.query(QQGroupBinding).filter(QQGroupBinding.group_id == group_id).first()
        if binding and binding.course_id:
            target_class = db.query(EduClass).filter(EduClass.course_id == binding.course_id).order_by(EduClass.id.desc()).first()
    if not target_class:
        target_class = db.query(EduClass).order_by(EduClass.id.desc()).first()
    if not target_class:
        raise HTTPException(status_code=400, detail="未找到可用班级")

    uploader_id = target_class.teacher_id
    if not uploader_id:
        teacher = db.query(SysUser).filter(SysUser.role == "TEACHER").order_by(SysUser.id.asc()).first()
        if teacher:
            uploader_id = teacher.id
    if not uploader_id:
        admin = db.query(SysUser).filter(SysUser.role == "ADMIN").order_by(SysUser.id.asc()).first()
        if admin:
            uploader_id = admin.id
    if not uploader_id:
        raise HTTPException(status_code=400, detail="未找到可用教师账号")

    await file.seek(0)
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过限制")

    upload_dir = Path(UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / f"{datetime.now().timestamp()}_{filename}"
    file_path.write_bytes(content)

    resource = ResProjectWork(
        uploader_id=uploader_id,
        class_id=target_class.id,
        title=final_title,
        description=description,
        file_url=str(file_path),
        audit_status="DRAFT",
        upload_mode="TEACHER",
        resource_type=(resource_type or "OTHER"),
        category="NORMAL",
        is_downloadable=True
    )
    if _is_sqlite(db):
        resource.id = _next_id(db, ResProjectWork)
    db.add(resource)
    db.commit()
    db.refresh(resource)

    log = QQBotLog(log_type="info", message=f"机器人上传资料: {final_title}")
    if _is_sqlite(db):
        log.id = _next_id(db, QQBotLog)
    db.add(log)
    db.commit()

    return {"id": resource.id, "message": "上传成功"}


# ==================== 技能系统接口 ====================
# 模仿 OpenClaw：技能 = SKILL.md 提示词包
class SkillCreate(BaseModel):
    """技能创建 - 包含提示词"""
    name: str
    description: str = ""
    emoji: str = ""
    prompt: str = ""  # SKILL.md 风格的提示词
    command_keyword: str = ""  # 触发关键词
    command_pattern: str = ""  # 触发正则
    priority: int = 0
    enabled: bool = True
    requires_bins: str = ""  # 需要的命令
    requires_env: str = ""  # 需要的环境变量


class SkillResponse(BaseModel):
    """技能响应"""
    id: int
    name: str
    description: str
    emoji: str
    prompt: str
    command_keyword: str
    command_pattern: str
    priority: int
    enabled: bool

    class Config:
        from_attributes = True


@router.get("/skills", response_model=List[SkillResponse])
def get_skills(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取所有技能"""
    skills = db.query(Skill).all()
    return skills


@router.post("/skills", response_model=SkillResponse)
def create_skill(
    skill_data: SkillCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """创建技能（SKILL.md 模式）"""
    skill = Skill(
        name=skill_data.name,
        description=skill_data.description,
        emoji=skill_data.emoji,
        prompt=skill_data.prompt,
        command_keyword=skill_data.command_keyword,
        command_pattern=skill_data.command_pattern,
        priority=skill_data.priority,
        enabled=skill_data.enabled,
        requires_bins=skill_data.requires_bins,
        requires_env=skill_data.requires_env
    )
    if _is_sqlite(db):
        skill.id = _next_id(db, Skill)
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return skill


@router.put("/skills/{skill_id}", response_model=SkillResponse)
def update_skill(
    skill_id: int,
    skill_data: SkillCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """更新技能"""
    skill = db.query(Skill).filter(Skill.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=404, detail="技能不存在")

    skill.name = skill_data.name
    skill.description = skill_data.description
    skill.emoji = skill_data.emoji
    skill.prompt = skill_data.prompt
    skill.command_keyword = skill_data.command_keyword
    skill.command_pattern = skill_data.command_pattern
    skill.priority = skill_data.priority
    skill.enabled = skill_data.enabled
    skill.requires_bins = skill_data.requires_bins
    skill.requires_env = skill_data.requires_env
    skill.updated_at = datetime.now()

    db.commit()
    db.refresh(skill)
    return skill


@router.delete("/skills/{skill_id}")
def delete_skill(
    skill_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除技能"""
    skill = db.query(Skill).filter(Skill.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=404, detail="技能不存在")

    # 删除关联的参考资料
    db.query(SkillReference).filter(SkillReference.skill_id == skill_id).delete()
    db.delete(skill)
    db.commit()

    return {"message": "删除成功"}


# ==================== 技能参考资料接口 ====================
class SkillReferenceCreate(BaseModel):
    """技能参考资料创建"""
    skill_id: int
    title: str
    content: str = ""
    file_path: Optional[str] = None
    keywords: str = ""


class SkillReferenceResponse(BaseModel):
    """技能参考资料响应"""
    id: int
    skill_id: int
    title: str
    content: str
    file_path: Optional[str]
    keywords: str

    class Config:
        from_attributes = True


@router.get("/skills/{skill_id}/references", response_model=List[SkillReferenceResponse])
def get_skill_references(
    skill_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取技能的所有参考资料"""
    refs = db.query(SkillReference).filter(SkillReference.skill_id == skill_id).all()
    return refs


@router.post("/skills/references", response_model=SkillReferenceResponse)
def create_skill_reference(
    ref_data: SkillReferenceCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """创建技能参考资料"""
    ref = SkillReference(
        skill_id=ref_data.skill_id,
        title=ref_data.title,
        content=ref_data.content,
        file_path=ref_data.file_path,
        keywords=ref_data.keywords
    )
    if _is_sqlite(db):
        ref.id = _next_id(db, SkillReference)
    db.add(ref)
    db.commit()
    db.refresh(ref)
    return ref


@router.delete("/skills/references/{ref_id}")
def delete_skill_reference(
    ref_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除技能参考资料"""
    ref = db.query(SkillReference).filter(SkillReference.id == ref_id).first()
    if not ref:
        raise HTTPException(status_code=404, detail="参考资料不存在")

    db.delete(ref)
    db.commit()
    return {"message": "删除成功"}


# ==================== 知识库接口 ====================
class KnowledgeCategoryCreate(BaseModel):
    name: str
    description: str = ""
    parent_id: Optional[int] = None


class KnowledgeCategoryResponse(BaseModel):
    id: int
    name: str
    description: str
    parent_id: Optional[int]

    class Config:
        from_attributes = True


class KnowledgeItemCreate(BaseModel):
    category_id: int
    title: str
    question: str
    answer: str
    keywords: str = ""
    file_url: Optional[str] = None
    enabled: bool = True


class KnowledgeItemResponse(BaseModel):
    id: int
    category_id: int
    title: str
    question: str
    answer: str
    keywords: str
    file_url: Optional[str]
    view_count: int
    enabled: bool

    class Config:
        from_attributes = True


@router.get("/knowledge/categories", response_model=List[KnowledgeCategoryResponse])
def get_knowledge_categories(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取知识库分类"""
    categories = db.query(KnowledgeCategory).all()
    return categories


@router.post("/knowledge/categories", response_model=KnowledgeCategoryResponse)
def create_knowledge_category(
    cat_data: KnowledgeCategoryCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """创建知识库分类"""
    cat = KnowledgeCategory(
        name=cat_data.name,
        description=cat_data.description,
        parent_id=cat_data.parent_id
    )
    if _is_sqlite(db):
        cat.id = _next_id(db, KnowledgeCategory)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.get("/knowledge/items", response_model=List[KnowledgeItemResponse])
def get_knowledge_items(
    category_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取知识库条目"""
    query = db.query(KnowledgeItem)
    if category_id:
        query = query.filter(KnowledgeItem.category_id == category_id)
    items = query.all()
    return items


@router.get("/knowledge/search")
def search_knowledge(
    q: str,
    limit: int = 5,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """搜索知识库"""
    from backend.app.knowledge_base import get_knowledge_base_service
    kb_service = get_knowledge_base_service(db)
    results = kb_service.search(q, limit)
    return {"results": results}


@router.get("/knowledge/hot")
def get_hot_knowledge(
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取热门知识条目"""
    from backend.app.knowledge_base import get_knowledge_base_service
    kb_service = get_knowledge_base_service(db)
    items = kb_service.get_hot_items(limit)
    return {"items": items}


@router.post("/knowledge/items", response_model=KnowledgeItemResponse)
def create_knowledge_item(
    item_data: KnowledgeItemCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """创建知识库条目"""
    item = KnowledgeItem(
        category_id=item_data.category_id,
        title=item_data.title,
        question=item_data.question,
        answer=item_data.answer,
        keywords=item_data.keywords,
        file_url=item_data.file_url,
        enabled=item_data.enabled
    )
    if _is_sqlite(db):
        item.id = _next_id(db, KnowledgeItem)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/knowledge/items/{item_id}", response_model=KnowledgeItemResponse)
def update_knowledge_item(
    item_id: int,
    item_data: KnowledgeItemCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """更新知识库条目"""
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")

    item.category_id = item_data.category_id
    item.title = item_data.title
    item.question = item_data.question
    item.answer = item_data.answer
    item.keywords = item_data.keywords
    item.file_url = item_data.file_url
    item.enabled = item_data.enabled
    item.updated_at = datetime.now()

    db.commit()
    db.refresh(item)
    return item


@router.delete("/knowledge/items/{item_id}")
def delete_knowledge_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除知识库条目"""
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")

    db.delete(item)
    db.commit()
    return {"message": "删除成功"}


# ==================== 记忆接口 ====================
@router.get("/memory/history")
def get_memory_history(
    platform: str = "qq",
    user_id: str = "",
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取用户对话历史"""
    from backend.app.memory_service import get_memory_service
    mem_service = get_memory_service(db)
    history = mem_service.get_conversation_history(platform, user_id, limit)
    return {"history": history}


@router.post("/memory/history")
def add_memory_message(
    platform: str = "qq",
    user_id: str = "",
    role: str = "user",
    content: str = "",
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """添加对话消息"""
    from backend.app.memory_service import get_memory_service
    mem_service = get_memory_service(db)
    msg = mem_service.add_message(platform, user_id, role, content)
    return {"id": msg.id, "created_at": msg.created_at.isoformat()}


@router.get("/memory/preferences")
def get_user_preferences(
    platform: str = "qq",
    user_id: str = "",
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取用户偏好"""
    from backend.app.memory_service import get_memory_service
    mem_service = get_memory_service(db)
    prefs = mem_service.get_all_preferences(platform, user_id)
    return {"preferences": prefs}


@router.post("/memory/preferences")
def set_user_preference(
    platform: str = "qq",
    user_id: str = "",
    key: str = "",
    value: Any = None,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """设置用户偏好"""
    from backend.app.memory_service import get_memory_service
    mem_service = get_memory_service(db)
    pref = mem_service.set_preference(platform, user_id, key, value)
    return {"message": "设置成功"}


@router.delete("/memory/clear")
def clear_memory(
    platform: str = "qq",
    user_id: str = "",
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """清除用户记忆"""
    from backend.app.memory_service import get_memory_service
    mem_service = get_memory_service(db)
    mem_service.clear_session_history(platform, user_id)
    return {"message": "记忆已清除"}


# ==================== 消息推送接口 ====================
class PushMessageRequest(BaseModel):
    content: str
    group_id: Optional[str] = None


@router.post("/push-message")
async def push_message(
    push_data: PushMessageRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    from backend.app.qq_pusher import get_pusher
    from backend.app.models.models import QQRobotConfig, QQGroupBinding
    config = db.query(QQRobotConfig).first()
    if not config or not config.app_id or not config.app_token:
        raise HTTPException(status_code=400, detail="机器人未配置")
    groups = db.query(QQGroupBinding).filter(QQGroupBinding.group_id == push_data.group_id).all() if push_data.group_id else db.query(QQGroupBinding).all()
    if not groups:
        raise HTTPException(status_code=400, detail="没有绑定的群")
    pusher = get_pusher(config.app_id, config.app_token)
    success_count = 0
    failed_count = 0
    for group in groups:
        group_type = getattr(group, 'group_type', 'group')
        try:
            if group_type == 'channel':
                result = await pusher.send_message_to_channel(channel_id=group.group_id, content=push_data.content)
            else:
                result = await pusher.send_message_to_group(group_id=group.group_id, content=push_data.content)
            if result:
                success_count += 1
            else:
                failed_count += 1
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"推送消息失败: {e}")
            failed_count += 1
    await pusher.close()
    return {"message": "推送完成", "success": success_count, "failed": failed_count}
