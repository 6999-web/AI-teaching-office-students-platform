from sqlalchemy import Column, BigInteger, String, Integer, DECIMAL, DateTime, Date, Text, Boolean, ForeignKey, create_engine, text, Index, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime, date
from sqlalchemy.exc import OperationalError
from pathlib import Path
from backend.app.config import DATABASE_URL
from passlib.context import CryptContext

Base = declarative_base()


# ==================== 用户模块 ====================
class SysUser(Base):
    __tablename__ = "sys_user"
    __table_args__ = (
        UniqueConstraint('student_id', 'class_id', name='uq_student_class'),
        UniqueConstraint('teacher_id', 'college', name='uq_teacher_college'),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)  # 登录账号
    password_hash = Column(String(255), nullable=False)
    real_name = Column(String(50), nullable=False)
    role = Column(String(20), nullable=False)  # STUDENT, TEACHER, ADMIN
    # 学号/工号 - 与姓名/班级/学院形成唯一绑定
    student_id = Column(String(20), nullable=True, index=True)  # 学号（学生）
    teacher_id = Column(String(20), nullable=True, index=True)  # 工号（教师）
    class_id = Column(BigInteger, ForeignKey("edu_class.id"), nullable=True)  # 所属班级（学生）
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    college = Column(String(100), nullable=True)
    bio = Column(Text, nullable=True)
    avatar_url = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)

    # 通知关系
    notifications = relationship("Notification", back_populates="user", order_by="desc(Notification.created_at)")


# ==================== 教学组织模块 ====================
class EduSemester(Base):
    __tablename__ = "edu_semester"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)  # "2026年春季学期"
    is_current = Column(Boolean, default=False)


class EduCourse(Base):
    __tablename__ = "edu_course"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)  # "人工智能导论"
    description = Column(Text)
    cover_url = Column(String(255))


class EduClass(Base):
    __tablename__ = "edu_class"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    course_id = Column(BigInteger, ForeignKey("edu_course.id"))
    semester_id = Column(BigInteger, ForeignKey("edu_semester.id"))
    teacher_id = Column(BigInteger, ForeignKey("sys_user.id"))
    name = Column(String(100), nullable=False)  # "24级计科1班"

    course = relationship("EduCourse")
    semester = relationship("EduSemester")
    teacher = relationship("SysUser", foreign_keys=[teacher_id])


class EduClassStudent(Base):
    __tablename__ = "edu_class_student"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    class_id = Column(BigInteger, ForeignKey("edu_class.id"))
    student_id = Column(BigInteger, ForeignKey("sys_user.id"))


# ==================== 超星数据模块 ====================
class CxLearningRecord(Base):
    __tablename__ = "cx_learning_record"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    student_id = Column(BigInteger, ForeignKey("sys_user.id"))
    class_id = Column(BigInteger, ForeignKey("edu_class.id"))
    video_duration_min = Column(Integer, default=0)
    task_completion_rate = Column(DECIMAL(5, 2), default=0)
    quiz_avg_score = Column(DECIMAL(5, 2), default=0)
    checkin_count = Column(Integer, default=0)
    sync_time = Column(DateTime, default=datetime.now)


# ==================== 资源与作品模块 ====================
class EduTeam(Base):
    """团队表"""
    __tablename__ = "edu_team"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    class_id = Column(BigInteger, ForeignKey("edu_class.id"))
    teacher_id = Column(BigInteger, ForeignKey("sys_user.id"))
    leader_id = Column(BigInteger, ForeignKey("sys_user.id"))  # 团队长
    created_by = Column(BigInteger, ForeignKey("sys_user.id"), nullable=True)  # 创建者ID（学生）
    name = Column(String(100), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.now)

    class_rel = relationship("EduClass")
    leader = relationship("SysUser", foreign_keys=[leader_id])
    teacher = relationship("SysUser", foreign_keys=[teacher_id])
    creator = relationship("SysUser", foreign_keys=[created_by])


class EduTeamMember(Base):
    """团队成员表"""
    __tablename__ = "edu_team_member"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    team_id = Column(BigInteger, ForeignKey("edu_team.id"))
    student_id = Column(BigInteger, ForeignKey("sys_user.id"))
    role = Column(String(20), default="MEMBER")  # LEADER / MEMBER
    joined_at = Column(DateTime, default=datetime.now)

    team = relationship("EduTeam")
    student = relationship("SysUser", foreign_keys=[student_id])


class ResProjectWork(Base):
    __tablename__ = "res_project_work"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    uploader_id = Column(BigInteger, ForeignKey("sys_user.id"))
    class_id = Column(BigInteger, ForeignKey("edu_class.id"))
    title = Column(String(200), nullable=False)
    team_members = Column(String(255))  # "张三, 李四"
    # 原有单文件字段（保留兼容）
    file_url = Column(String(500))
    # 新增多文件字段（支持多模态作品）
    ppt_url = Column(String(500))       # PPT文件（成果介绍入口，必填）
    doc_url = Column(String(500))       # 说明文档
    video_url = Column(String(500))     # 视频文件
    image_urls = Column(Text)            # 图片集（逗号分隔）
    code_url = Column(String(500))      # 代码压缩包
    other_files = Column(Text)           # 其他附件（JSON格式）
    description = Column(Text)           # 作品描述
    upload_mode = Column(String(20))    # STUDENT / TEACHER
    resource_type = Column(String(50))  # 教学资源类型：SLIDE, LESSON_PLAN, REFERENCE, VIDEO, OTHER

    category = Column(String(50))  # NORMAL, PRACTICE, INTRO_A
    practice_tag = Column(String(50))  # 设计方案/验证结果/风险研判
    audit_status = Column(String(20), default="PENDING")  # PENDING, APPROVED, REJECTED
    is_downloadable = Column(Boolean, default=True)

    # 归档相关字段
    team_id = Column(BigInteger, ForeignKey("edu_team.id"), nullable=True)  # 关联团队
    work_type = Column(String(20), default="INDIVIDUAL")  # INDIVIDUAL（个人作业）/ TEAM（团队作业）
    is_archived = Column(Boolean, default=False)  # 是否已归档
    archive_time = Column(DateTime, nullable=True)  # 归档时间
    archive_semester = Column(String(50), nullable=True)  # 归档学期
    teacher_name = Column(String(50))

    # 评委分数（个人作品）
    judge1_name = Column(String(50))   # 评委1姓名
    judge1_score = Column(DECIMAL(5, 2))  # 评委1分数
    judge2_name = Column(String(50))   # 评委2姓名
    judge2_score = Column(DECIMAL(5, 2))  # 评委2分数
    final_score = Column(DECIMAL(5, 2))   # 最终分数（平均分）

    created_at = Column(DateTime, default=datetime.now)


# ==================== 论坛模块 ====================
class ForumPost(Base):
    __tablename__ = "forum_post"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    class_id = Column(BigInteger, ForeignKey("edu_class.id"))
    author_id = Column(BigInteger, ForeignKey("sys_user.id"))
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    audit_status = Column(String(20), default="PENDING")  # PENDING, APPROVED, REJECTED
    reject_reason = Column(Text, nullable=True)  # 驳回理由
    tags = Column(String(255))
    created_at = Column(DateTime, default=datetime.now)
    view_count = Column(Integer, default=0)
    like_count = Column(Integer, default=0)  # 点赞数量

    author = relationship("SysUser")


class ForumLike(Base):
    """帖子点赞表"""
    __tablename__ = "forum_like"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    post_id = Column(BigInteger, ForeignKey("forum_post.id"), nullable=False)
    user_id = Column(BigInteger, ForeignKey("sys_user.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    # 防止重复点赞
    __table_args__ = (
        UniqueConstraint('post_id', 'user_id', name='uix_post_user_like'),
    )


class ForumReply(Base):
    __tablename__ = "forum_reply"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    post_id = Column(BigInteger, ForeignKey("forum_post.id"))
    author_id = Column(BigInteger, ForeignKey("sys_user.id"))
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)


# ==================== 通知模块 ====================
class Notification(Base):
    """通知表"""
    __tablename__ = "notifications"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("sys_user.id"), nullable=False, index=True)
    type = Column(String(50), nullable=False, index=True)  # 通知类型
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    related_id = Column(BigInteger, nullable=True)
    related_type = Column(String(50), nullable=True)
    is_read = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, default=datetime.now, index=True)
    read_at = Column(DateTime, nullable=True)

    # 关系
    user = relationship("SysUser", back_populates="notifications")


# ==================== 答辩模块 ====================
# 保留历史数据表（不删除）
class DefenseFlow(Base):
    __tablename__ = "defense_flow"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("res_project_work.id"))
    schedule_id = Column(Integer, ForeignKey("defense_schedule.id"), nullable=True)
    student_group_id = Column(String(100))
    remote_defense_id = Column(String(100))
    stage = Column(String(50), default="组队中")  # 组队中/草稿/等待评审/打分完成
    final_score = Column(DECIMAL(5, 2), default=0)
    teacher_comment = Column(Text)
    created_at = Column(DateTime, default=datetime.now)


class DefenseSchedule(Base):
    """答辩安排"""
    __tablename__ = "defense_schedule"

    id = Column(Integer, primary_key=True, autoincrement=True)
    class_id = Column(Integer, ForeignKey("edu_class.id"))
    host_user_id = Column(Integer, ForeignKey("sys_user.id"))  # 主持人（创建者）
    title = Column(String(200))  # 答辩标题
    defense_date = Column(Date)  # 答辩日期
    start_time = Column(String(10))  # 开始时间，如 "09:00"
    end_time = Column(String(10))  # 结束时间
    location = Column(String(100))  # 答辩地点
    requirements = Column(Text)  # 答辩要求说明
    presenting_time = Column(Integer, default=600)  # 路演/PPT讲解时长(秒)，默认10分钟
    scoring_time = Column(Integer, default=60)  # 评委评分时长(秒)，默认1分钟
    defense_time = Column(Integer, default=300)  # 答辩时长(秒)，默认5分钟
    needs_defense = Column(Boolean, default=False)  # 是否需要答辩环节，默认关闭
    needs_roadshow = Column(Boolean, default=True)  # 是否需要路演环节，默认开启
    score_dimensions = Column(Text, nullable=True)  # 评分维度 JSON: [{"name": "内容完整性", "weight": 40}, {"name": "成果展示", "weight": 30}, ...]
    status = Column(String(20), default="DRAFT")  # DRAFT/PUBLISHED/IN_PROGRESS/FINISHED
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class DefenseScheduleInvitee(Base):
    """答辩安排受邀老师表"""
    __tablename__ = "defense_schedule_invitee"

    id = Column(Integer, primary_key=True, autoincrement=True)
    schedule_id = Column(Integer, ForeignKey("defense_schedule.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("sys_user.id"), nullable=False)  # 被邀请的老师用户ID
    created_at = Column(DateTime, default=datetime.now)


class DefenseTeam(Base):
    """答辩组别表"""
    __tablename__ = "defense_team"

    id = Column(Integer, primary_key=True, autoincrement=True)
    schedule_id = Column(Integer, ForeignKey("defense_schedule.id"), nullable=False)
    team_number = Column(Integer, nullable=False)  # 组号（1,2,3...）
    work_title = Column(String(500), nullable=False)  # 作品名称

    # 成员信息 JSON: [{"user_id": 1, "name": "张三", "student_id": "2021001"}, ...]
    members = Column(Text, nullable=False)

    display_order = Column(Integer, default=0)  # 展示顺序
    status = Column(String(20), default="PENDING")  # PENDING/PRESENTING/SCORED/FINISHED

    final_score = Column(DECIMAL(5, 2), nullable=True)  # 最终得分（所有评委平均）
    ppt_url = Column(String(500), nullable=True)  # PPT文件URL
    pdf_url = Column(String(500), nullable=True)  # PDF文件URL（PPT转换后）
    ppt_submitted = Column(Boolean, default=False)  # 是否已提交PPT材料
    leader_id = Column(BigInteger, ForeignKey("sys_user.id"), nullable=True)  # 队伍组长ID
    apply_status = Column(String(20), default="APPLYING")  # 申请状态: PENDING/APPLYING/APPROVED
    created_at = Column(DateTime, default=datetime.now)


class DefenseTeamApplication(Base):
    """答辩队伍申请表"""
    __tablename__ = "defense_team_application"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    schedule_id = Column(Integer, ForeignKey("defense_schedule.id"), nullable=False)
    applicant_id = Column(BigInteger, ForeignKey("sys_user.id"), nullable=False)  # 申请人
    work_title = Column(String(500), nullable=False)  # 作品名称
    members = Column(Text, nullable=False)  # JSON: 成员列表
    status = Column(String(20), default="PENDING")  # PENDING/APPROVED/REJECTED
    team_id = Column(Integer, ForeignKey("defense_team.id"), nullable=True)  # 分配到的队伍ID
    leader_id = Column(BigInteger, ForeignKey("sys_user.id"), nullable=True)  # 组长ID
    rejection_reason = Column(Text, nullable=True)  # 驳回原因
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class DefenseJury(Base):
    """答辩评委配置表"""
    __tablename__ = "defense_jury"

    id = Column(Integer, primary_key=True, autoincrement=True)
    schedule_id = Column(Integer, ForeignKey("defense_schedule.id"), nullable=False)
    jury_user_id = Column(Integer, ForeignKey("sys_user.id"), nullable=False)  # 评委用户ID

    sort_order = Column(Integer, default=0)  # 排序
    is_active = Column(Boolean, default=True)  # 是否启用
    created_at = Column(DateTime, default=datetime.now)


class DefenseSession(Base):
    """答辩现场阶段控制表"""
    __tablename__ = "defense_session"

    id = Column(Integer, primary_key=True, autoincrement=True)
    schedule_id = Column(Integer, ForeignKey("defense_schedule.id"), nullable=False)

    current_team_index = Column(Integer, default=0)  # 当前队伍索引（0-based）

    # 阶段：PRESENTING-答辩陈述 / JURY-评委评分 / FINISHED-全部完成
    stage = Column(String(30), default="PRESENTING")

    presenting_end_time = Column(DateTime)  # 答辩陈述结束时间
    scoring_end_time = Column(DateTime)  # 评委评分结束时间
    presenting_remaining = Column(Integer, nullable=True)  # 暂停时保存的剩余时间（秒）
    scoring_remaining = Column(Integer, nullable=True)  # 暂停时保存的剩余时间（秒）

    started_at = Column(DateTime, default=datetime.now)
    ended_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)


class DefenseJuryScore(Base):
    """评委评分明细表"""
    __tablename__ = "defense_jury_score"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("defense_session.id"), nullable=False)
    team_id = Column(Integer, ForeignKey("defense_team.id"), nullable=False)
    jury_id = Column(Integer, ForeignKey("sys_user.id"), nullable=False)

    score = Column(DECIMAL(5, 2), default=0)
    comment = Column(Text)
    dimension_scores = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.now)


# ==================== 成绩模块 ====================
class ScoreRule(Base):
    __tablename__ = "score_rule"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    class_id = Column(BigInteger, ForeignKey("edu_class.id"), unique=True)
    weight_checkin = Column(DECIMAL(4, 2), default=0.20)
    weight_cx_task = Column(DECIMAL(4, 2), default=0.30)
    weight_defense = Column(DECIMAL(4, 2), default=0.50)
    updated_at = Column(DateTime, default=datetime.now)


class ScoreRecord(Base):
    __tablename__ = "score_record"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    student_id = Column(BigInteger, ForeignKey("sys_user.id"))
    class_id = Column(BigInteger, ForeignKey("edu_class.id"))
    base_checkin_score = Column(DECIMAL(5, 2), default=0)
    base_cx_task_score = Column(DECIMAL(5, 2), default=0)
    base_defense_score = Column(DECIMAL(5, 2), default=0)
    computed_total = Column(DECIMAL(5, 2), default=0)
    last_modified_by = Column(BigInteger)
    updated_at = Column(DateTime, default=datetime.now)


# ==================== QQ机器人模块 ====================
class QQRobotConfig(Base):
    __tablename__ = "qq_robot_config"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(50))  # 机器人名称
    app_id = Column(String(100))  # AppID
    app_token = Column(String(200))  # Token
    encryption_key = Column(String(200))  # 密钥
    enabled = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)


class QQGroupBinding(Base):
    __tablename__ = "qq_group_binding"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    group_id = Column(String(50))  # QQ群号或频道ID
    group_name = Column(String(100))  # 群名称
    group_type = Column(String(20), default="group")  # group=QQ群, channel=QQ频道
    course_id = Column(BigInteger, ForeignKey("edu_course.id"), nullable=True)  # 绑定的课程ID
    bound_at = Column(DateTime, default=datetime.now)


class QQNotificationRule(Base):
    __tablename__ = "qq_notification_rule"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    new_resource_alert = Column(Boolean, default=True)  # 新资料提醒
    update_alert = Column(Boolean, default=True)  # 更新提醒
    mention_teacher = Column(Boolean, default=True)  # @相关教师
    template_content = Column(Text)  # 通知模板
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)


class QQCommand(Base):
    __tablename__ = "qq_command"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    command_keyword = Column(String(50))  # 指令关键词
    response_content = Column(Text)  # 回复内容
    is_auto_reply = Column(Boolean, default=False)  # 是否自动回复
    is_help = Column(Boolean, default=False)  # 是否帮助菜单
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)


class QQBotLog(Base):
    __tablename__ = "qq_bot_log"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    log_type = Column(String(20))  # info/error/warning
    message = Column(Text)  # 日志内容
    created_at = Column(DateTime, default=datetime.now)


# ==================== 技能系统模块 ====================
class Skill(Base):
    """
    技能定义 - 模仿 OpenClaw 的 SKILL.md 提示词包
    核心是 prompt 字段，包含如何完成任务的指令
    """
    __tablename__ = "skill"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False)  # 技能名称
    description = Column(Text)  # 技能描述（触发条件，用于元数据）
    emoji = Column(String(10))  # 图标
    prompt = Column(Text)  # SKILL.md 风格的提示词（核心！）
    command_keyword = Column(String(100))  # 触发关键词
    command_pattern = Column(String(200))  # 触发正则表达式
    enabled = Column(Boolean, default=True)  # 是否启用
    priority = Column(Integer, default=0)  # 优先级
    requires_bins = Column(Text)  # 需要的命令（如 "curl,python"）
    requires_env = Column(Text)  # 需要的环境变量
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)


class SkillReference(Base):
    """
    技能参考资料 - 对应 OpenClaw 的 references/ 目录
    当技能触发时，按需加载到上下文
    """
    __tablename__ = "skill_reference"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    skill_id = Column(BigInteger, ForeignKey("skill.id"))
    title = Column(String(100))  # 参考资料标题
    content = Column(Text)  # 参考内容（Markdown）
    file_path = Column(String(255))  # 外部文件路径
    keywords = Column(Text)  # 关联关键词
    created_at = Column(DateTime, default=datetime.now)


# ==================== 知识库模块 ====================
class KnowledgeCategory(Base):
    __tablename__ = "knowledge_category"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)  # 分类名称
    description = Column(Text)  # 分类描述
    parent_id = Column(BigInteger, nullable=True)  # 父分类ID
    created_at = Column(DateTime, default=datetime.now)


class KnowledgeItem(Base):
    __tablename__ = "knowledge_item"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    category_id = Column(BigInteger, ForeignKey("knowledge_category.id"))
    title = Column(String(200), nullable=False)  # 标题
    question = Column(Text)  # 问题/关键词
    answer = Column(Text, nullable=False)  # 答案内容
    keywords = Column(Text)  # 搜索关键词（逗号分隔）
    file_url = Column(String(500))  # 附件链接
    view_count = Column(Integer, default=0)  # 查看次数
    enabled = Column(Boolean, default=True)  # 是否启用
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)


# ==================== 记忆模块 ====================
class UserSession(Base):
    __tablename__ = "user_session"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    platform = Column(String(20))  # qq/feishu/discord
    user_id = Column(String(100))  # 用户ID
    session_key = Column(String(100))  # 会话标识
    last_message_at = Column(DateTime, default=datetime.now)
    created_at = Column(DateTime, default=datetime.now)


class ConversationMemory(Base):
    __tablename__ = "conversation_memory"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(BigInteger, ForeignKey("user_session.id"))
    role = Column(String(20))  # user/assistant
    content = Column(Text)  # 消息内容
    created_at = Column(DateTime, default=datetime.now)


class UserPreference(Base):
    __tablename__ = "user_preference"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    platform = Column(String(20))
    user_id = Column(String(100))
    preference_key = Column(String(50))  # preference_name
    preference_value = Column(Text)  # JSON格式存储
    updated_at = Column(DateTime, default=datetime.now)


# ==================== 用户表情包模块 ====================
class UserStickerPackage(Base):
    """用户表情包分组"""
    __tablename__ = "user_sticker_package"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("sys_user.id"), nullable=False)
    name = Column(String(50), nullable=False)  # 分组名称
    icon = Column(String(20), default="📦")  # 分组图标
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)


class UserSticker(Base):
    """用户表情包图片"""
    __tablename__ = "user_sticker"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("sys_user.id"), nullable=False)
    package_id = Column(BigInteger, ForeignKey("user_sticker_package.id"), nullable=False)
    name = Column(String(50))  # 表情名称
    url = Column(Text, nullable=False)  # CDN URL
    created_at = Column(DateTime, default=datetime.now)


# 创建引擎
project_root = Path(__file__).resolve().parents[3]
sqlite_db_path = (project_root / "backend" / "edu_platform_dev.db").resolve()
sqlite_url = f"sqlite:///{sqlite_db_path.as_posix()}"

engine = create_engine(DATABASE_URL, echo=False)
try:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
except OperationalError:
    engine = create_engine(sqlite_url, echo=False, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)



def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "sqlite":
        from sqlalchemy import text
        with engine.connect() as conn:
            cols = [row[1] for row in conn.execute(text("PRAGMA table_info('qq_group_binding')")).fetchall()]
            if "group_type" not in cols:
                conn.execute(text("ALTER TABLE qq_group_binding ADD COLUMN group_type VARCHAR(20) DEFAULT 'group'"))
            conn.execute(text("UPDATE qq_group_binding SET group_type='group' WHERE group_type IS NULL OR group_type=''"))
            skill_cols = [row[1] for row in conn.execute(text("PRAGMA table_info('skill')")).fetchall()]
            if "description" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN description TEXT"))
            if "emoji" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN emoji VARCHAR(10)"))
            if "prompt" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN prompt TEXT"))
            if "command_keyword" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN command_keyword VARCHAR(100)"))
            if "command_pattern" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN command_pattern VARCHAR(200)"))
            if "enabled" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN enabled BOOLEAN DEFAULT 1"))
            if "priority" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN priority INTEGER DEFAULT 0"))
            if "requires_bins" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN requires_bins TEXT"))
            if "requires_env" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN requires_env TEXT"))
            if "created_at" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN created_at DATETIME"))
            if "updated_at" not in skill_cols:
                conn.execute(text("ALTER TABLE skill ADD COLUMN updated_at DATETIME"))

            # defense_schedule 新字段迁移
            defense_schedule_cols = [row[1] for row in conn.execute(text("PRAGMA table_info('defense_schedule')")).fetchall()]
            if "presenting_time" not in defense_schedule_cols:
                conn.execute(text("ALTER TABLE defense_schedule ADD COLUMN presenting_time INTEGER DEFAULT 600"))
            if "scoring_time" not in defense_schedule_cols:
                conn.execute(text("ALTER TABLE defense_schedule ADD COLUMN scoring_time INTEGER DEFAULT 60"))
            if "requirements" not in defense_schedule_cols:
                conn.execute(text("ALTER TABLE defense_schedule ADD COLUMN requirements TEXT"))
            if "updated_at" not in defense_schedule_cols:
                conn.execute(text("ALTER TABLE defense_schedule ADD COLUMN updated_at DATETIME"))
            if "host_user_id" not in defense_schedule_cols:
                conn.execute(text("ALTER TABLE defense_schedule ADD COLUMN host_user_id INTEGER"))
            if "needs_defense" not in defense_schedule_cols:
                conn.execute(text("ALTER TABLE defense_schedule ADD COLUMN needs_defense BOOLEAN DEFAULT 0"))
            if "needs_roadshow" not in defense_schedule_cols:
                conn.execute(text("ALTER TABLE defense_schedule ADD COLUMN needs_roadshow BOOLEAN DEFAULT 1"))
            if "defense_time" not in defense_schedule_cols:
                conn.execute(text("ALTER TABLE defense_schedule ADD COLUMN defense_time INTEGER DEFAULT 300"))
            # 设置默认值
            conn.execute(text("UPDATE defense_schedule SET presenting_time=600 WHERE presenting_time IS NULL"))
            conn.execute(text("UPDATE defense_schedule SET scoring_time=60 WHERE scoring_time IS NULL"))
            conn.execute(text("UPDATE defense_schedule SET defense_time=300 WHERE defense_time IS NULL"))

            # 创建 defense_schedule_invitee 表
            invitee_table_exists = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='defense_schedule_invitee'")).fetchone()
            if not invitee_table_exists:
                conn.execute(text("""
                    CREATE TABLE defense_schedule_invitee (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        schedule_id INTEGER NOT NULL,
                        user_id INTEGER NOT NULL,
                        created_at DATETIME
                    )
                """))

            defense_flow_cols = [row[1] for row in conn.execute(text("PRAGMA table_info('defense_flow')")).fetchall()]
            if "schedule_id" not in defense_flow_cols:
                conn.execute(text("ALTER TABLE defense_flow ADD COLUMN schedule_id INTEGER"))
            conn.execute(text("""
                UPDATE defense_flow
                SET schedule_id = (
                    SELECT ds.id
                    FROM defense_schedule ds
                    JOIN res_project_work rp ON rp.id = defense_flow.project_id
                    WHERE ds.class_id = rp.class_id
                      AND ds.status = 'PUBLISHED'
                    ORDER BY ds.defense_date DESC, ds.id DESC
                    LIMIT 1
                )
                WHERE schedule_id IS NULL
            """))

            defense_session_cols = [row[1] for row in conn.execute(text("PRAGMA table_info('defense_session')")).fetchall()]
            if "presenting_end_time" not in defense_session_cols:
                conn.execute(text("ALTER TABLE defense_session ADD COLUMN presenting_end_time DATETIME"))
            if "scoring_end_time" not in defense_session_cols:
                conn.execute(text("ALTER TABLE defense_session ADD COLUMN scoring_end_time DATETIME"))
            if "ended_at" not in defense_session_cols:
                conn.execute(text("ALTER TABLE defense_session ADD COLUMN ended_at DATETIME"))

            # defense_team 新字段迁移
            defense_team_cols = [row[1] for row in conn.execute(text("PRAGMA table_info('defense_team')")).fetchall()]
            if "ppt_submitted" not in defense_team_cols:
                conn.execute(text("ALTER TABLE defense_team ADD COLUMN ppt_submitted BOOLEAN DEFAULT 0"))
            if "leader_id" not in defense_team_cols:
                conn.execute(text("ALTER TABLE defense_team ADD COLUMN leader_id INTEGER"))
            if "pdf_url" not in defense_team_cols:
                conn.execute(text("ALTER TABLE defense_team ADD COLUMN pdf_url VARCHAR(500)"))
            conn.execute(text("UPDATE defense_team SET ppt_submitted=1 WHERE ppt_url IS NOT NULL AND ppt_url != ''"))

            # forum_post like_count 字段迁移
            forum_post_cols = [row[1] for row in conn.execute(text("PRAGMA table_info('forum_post')")).fetchall()]
            if "like_count" not in forum_post_cols:
                conn.execute(text("ALTER TABLE forum_post ADD COLUMN like_count INTEGER DEFAULT 0"))

            # 创建 forum_like 表
            forum_like_table_exists = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='forum_like'")).fetchone()
            if not forum_like_table_exists:
                conn.execute(text("""
                    CREATE TABLE forum_like (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        post_id INTEGER NOT NULL,
                        user_id INTEGER NOT NULL,
                        created_at DATETIME,
                        UNIQUE(post_id, user_id)
                    )
                """))

            # 修复 notifications 表的 id 字段（确保 AUTOINCREMENT）
            notif_cols = [row[1] for row in conn.execute(text("PRAGMA table_info('notifications')")).fetchall()]
            if "id" in notif_cols:
                # 检查 id 是否是 AUTOINCREMENT（即 INTEGER PRIMARY KEY AUTOINCREMENT）
                # SQLite 中如果 id 不是自增的，插入 NULL 会失败
                # 通过尝试插入一条记录来检测
                try:
                    conn.execute(text("INSERT INTO notifications (id, user_id, type, title, content) VALUES (NULL, 1, 'test', 'test', 'test')"))
                    conn.execute(text("DELETE FROM notifications WHERE type='test'"))
                except Exception:
                    # id 没有自增，需要重建表
                    conn.execute(text("""
                        CREATE TABLE notifications_new (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            user_id INTEGER NOT NULL,
                            type VARCHAR(50) NOT NULL,
                            title VARCHAR(200) NOT NULL,
                            content TEXT NOT NULL,
                            related_id INTEGER,
                            related_type VARCHAR(50),
                            is_read BOOLEAN DEFAULT 0,
                            created_at DATETIME,
                            read_at DATETIME
                        )
                    """))
                    conn.execute(text("""
                        INSERT INTO notifications_new (user_id, type, title, content, related_id, related_type, is_read, created_at, read_at)
                        SELECT user_id, type, title, content, related_id, related_type, is_read, created_at, read_at FROM notifications
                    """))
                    conn.execute(text("DROP TABLE notifications"))
                    conn.execute(text("ALTER TABLE notifications_new RENAME TO notifications"))
                    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_notifications_user_id ON notifications(user_id)"))
                    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_notifications_type ON notifications(type)"))
                    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_notifications_is_read ON notifications(is_read)"))

            conn.commit()
    db = SessionLocal()
    try:
        pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

        if db.query(SysUser).count() == 0:
            # 首次启动创建默认账户（仅用于开发环境）
            db.add_all([
                SysUser(id=1, username="admin", password_hash=pwd_context.hash("admin123"), real_name="系统管理员", role="ADMIN"),
                SysUser(id=2, username="T001", password_hash=pwd_context.hash("teacher123"), real_name="张老师", role="TEACHER"),
                SysUser(id=3, username="S001", password_hash=pwd_context.hash("student123"), real_name="学生A", role="STUDENT"),
                SysUser(id=4, username="S002", password_hash=pwd_context.hash("student123"), real_name="学生B", role="STUDENT"),
                SysUser(id=5, username="S003", password_hash=pwd_context.hash("student123"), real_name="学生C", role="STUDENT"),
            ])
            db.commit()

        if db.query(EduSemester).count() == 0:
            db.add(EduSemester(id=1, name="2026年春季学期", is_current=True))
            db.commit()

        if db.query(EduCourse).count() == 0:
            db.add(EduCourse(id=1, name="人工智能导论A"))
            db.commit()

        if db.query(EduClass).count() == 0:
            db.add(EduClass(
                id=1,
                semester_id=1,
                course_id=1,
                teacher_id=2,
                name="24级计科1班"
            ))
            db.commit()

        if db.query(EduClassStudent).count() == 0:
            db.add_all([
                EduClassStudent(id=1, class_id=1, student_id=3),
                EduClassStudent(id=2, class_id=1, student_id=4),
                EduClassStudent(id=3, class_id=1, student_id=5),
            ])
            db.commit()

        # 添加示例技能（SKILL.md 提示词包模式）
        if db.query(Skill).count() == 0:
            db.add_all([
                Skill(
                    id=1,
                    name="备课助手",
                    description="备课资料相关问题",
                    emoji="📚",
                    prompt="当用户询问备课相关问题时，请提供以下信息：\n1. 最新的飞书备课资料已更新\n2. 提醒用户查看群通知\n3. 如有需要可以提供教案下载链接",
                    command_keyword="备课",
                    command_pattern="备课|教案|教学资料",
                    priority=10
                ),
                Skill(
                    id=2,
                    name="课程咨询",
                    description="课程安排和考试相关信息",
                    emoji="🎓",
                    prompt="当用户询问课程相关问题时：\n- 课程表：周一、周三上午8:00-10:00，人工智能导论A\n- 考试安排：期末进行，具体时间请查看教务系统\n- 如有变更会及时通知",
                    command_keyword="课程",
                    command_pattern="课程|考试|安排",
                    priority=5
                ),
                Skill(
                    id=3,
                    name="答疑助手",
                    description="常见问题解答",
                    emoji="❓",
                    prompt="你是一个友好的课程助手。请根据用户问题，从知识库中搜索相关信息回答。\n可用指令：\n- 帮助：查看所有指令\n- 资料：获取课程资料\n- 作业：了解作业要求\n- 成绩：查询个人成绩",
                    command_keyword="帮助",
                    command_pattern="帮助|如何|怎么",
                    priority=3
                ),
            ])
            db.commit()

        # 添加示例知识库分类
        if db.query(KnowledgeCategory).count() == 0:
            db.add_all([
                KnowledgeCategory(id=1, name="课程介绍", description="人工智能导论课程介绍"),
                KnowledgeCategory(id=2, name="教学安排", description="课程教学计划和安排"),
                KnowledgeCategory(id=3, name="常见问题", description="学生常见问题解答"),
            ])
            db.commit()

        # 添加示例知识库条目
        if db.query(KnowledgeItem).count() == 0:
            db.add_all([
                KnowledgeItem(
                    id=1,
                    category_id=1,
                    title="什么是人工智能导论A？",
                    question="什么是人工智能导论A",
                    answer="人工智能导论A是一门介绍人工智能基础知识的通识课程，主要涵盖AI概念、发展历史、核心技术原理、应用场景等内容。",
                    keywords="人工智能,导论,AI,课程介绍"
                ),
                KnowledgeItem(
                    id=2,
                    category_id=2,
                    title="课程考核方式",
                    question="如何考核/考试怎么考/评分标准",
                    answer="课程考核由三部分组成：平时成绩（签到+作业）占50%，期中考核占20%，期末答辩占30%。",
                    keywords="考核,考试,评分,成绩"
                ),
                KnowledgeItem(
                    id=3,
                    category_id=3,
                    title="如何提交作业",
                    question="怎么提交作业/作业提交方式",
                    answer="作业通过平台提交：登录后进入对应课程→资源区→上传作业。请在截止日期前提交，逾期将扣除相应分数。",
                    keywords="作业,提交,上传"
                ),
                KnowledgeItem(
                    id=4,
                    category_id=3,
                    title="如何查看成绩",
                    question="查看成绩/成绩查询",
                    answer="成绩可在平台的成绩模块查看。教师录入成绩后，学生可登录平台查看个人成绩明细。",
                    keywords="成绩,查询,分数"
                ),
            ])
            db.commit()

        # 添加答辩测试数据 - 只在相关表为空时添加
        if db.query(EduTeam).count() == 0:
            teams = [
                EduTeam(id=1, class_id=1, teacher_id=1, leader_id=1, name="AI辅助证据整理与逻辑验证系统"),
                EduTeam(id=2, class_id=1, teacher_id=1, leader_id=2, name="多模态警情预警分析平台"),
                EduTeam(id=3, class_id=1, teacher_id=1, leader_id=3, name="智能巡逻路径优化系统"),
                EduTeam(id=4, class_id=1, teacher_id=1, leader_id=4, name="证据链可视化辅助工具"),
                EduTeam(id=5, class_id=1, teacher_id=1, leader_id=5, name="舆情风险识别与分级模型"),
            ]
            db.add_all(teams)
            db.commit()

        schedule_id = 1
        if db.query(DefenseSchedule).count() == 0:
            from datetime import datetime, date, timedelta
            # 添加示例答辩安排
            schedule = DefenseSchedule(
                class_id=1,
                title="2026春季AI课程答辩",
                defense_date=date(2026, 3, 18),
                start_time="09:00",
                end_time="17:00",
                location="教学楼301",
                requirements="请各组提前准备好答辩材料",
                presenting_time=600,  # 10分钟
                scoring_time=60,       # 1分钟
                status="PUBLISHED"
            )
            db.add(schedule)
            db.commit()
            # 获取刚插入的schedule ID
            schedule_id = schedule.id

            # 添加示例组别
            teams_data = [
                {"team_number": 1, "work_title": "AI辅助证据整理系统", "members": [{"user_id": 3, "name": "学生A", "student_id": "2021001"}]},
                {"team_number": 2, "work_title": "智能警情分析平台", "members": [{"user_id": 4, "name": "学生B", "student_id": "2021002"}]},
                {"team_number": 3, "work_title": "路径优化系统", "members": [{"user_id": 5, "name": "学生C", "student_id": "2021003"}]},
            ]
            import json
            for i, t in enumerate(teams_data):
                team = DefenseTeam(
                    schedule_id=schedule_id,
                    team_number=t["team_number"],
                    work_title=t["work_title"],
                    members=json.dumps(t["members"], ensure_ascii=False),
                    display_order=i+1,
                    status="PENDING"
                )
                db.add(team)
            db.commit()

            # 添加示例评委
            jury = DefenseJury(
                schedule_id=schedule_id,
                jury_user_id=2,  # 张老师
                sort_order=1,
                is_active=True
            )
            db.add(jury)
            db.commit()

        db.commit()
    finally:
        db.close()
