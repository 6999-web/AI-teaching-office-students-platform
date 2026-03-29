from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime, timedelta
from typing import Optional, List
from backend.app.models.models import SysUser, EduClassStudent, ResProjectWork, ForumPost, ForumReply, DefenseFlow, ScoreRecord, CxLearningRecord, ScoreRule, EduClass as EduClassModel, Notification, get_db
from backend.app.routers.auth import get_current_user_optional

router = APIRouter(prefix="/api/v1/dashboard", tags=["首页统计"])


# ==================== Pydantic Models ====================
class DashboardStatsResponse(BaseModel):
    total_students: int  # 班级总人数
    pending_homework: int  # 待完成作业
    pending_defense: int  # 待答辩项目
    current_score: float  # 当前平时分
    pending_audit_resources: int  # 待审核作品
    pending_audit_posts: int  # 待审核帖子
    pending_review_defense: int  # 待评审答辩
    weekly_forum_posts: int  # 本周论坛发帖数


class LearningTrendResponse(BaseModel):
    dates: list[str]
    values: list[int]


class RecentActivity(BaseModel):
    """最近动态项"""
    id: int
    type: str  # upload:作品上传, homework:测验完成, forum:发帖/回复, defense:答辩状态, score:成绩规则
    title: str
    time: str
    time_ago: str
    user_name: Optional[str] = None
    extra: Optional[dict] = None


class RecentActivitiesResponse(BaseModel):
    activities: List[RecentActivity]


class TeacherClassInfo(BaseModel):
    """教师班级信息"""
    id: int
    class_name: str
    course_name: str
    semester_name: str
    student_count: int
    pending_resources: int = 0
    pending_defense: int = 0


# ==================== API接口 ====================
@router.get("/stats")
def get_dashboard_stats(
    class_id: int = 1,  # 默认为班级1
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取首页统计数据"""
    # 获取班级学生数
    class_students = db.query(EduClassStudent).filter(EduClassStudent.class_id == class_id).all()
    total_students = len(class_students)

    # 获取待审核作品数
    pending_resources = db.query(ResProjectWork).filter(
        ResProjectWork.class_id == class_id,
        ResProjectWork.audit_status == "PENDING"
    ).count()

    # 获取待审核帖子数
    pending_posts = db.query(ForumPost).filter(
        ForumPost.class_id == class_id,
        ForumPost.audit_status == "PENDING"
    ).count()

    # 获取待评审答辩数
    pending_defense = db.query(DefenseFlow).join(ResProjectWork).filter(
        ResProjectWork.class_id == class_id,
        DefenseFlow.stage == "等待评审"
    ).count()

    # 获取当前用户成绩
    current_score = 0.0
    if current_user and current_user.role == "STUDENT":
        score_record = db.query(ScoreRecord).filter(
            ScoreRecord.student_id == current_user.id,
            ScoreRecord.class_id == class_id
        ).first()
        if score_record:
            current_score = float(score_record.computed_total or 0)

    # 本周论坛发帖数
    from datetime import timedelta
    week_ago = datetime.now() - timedelta(days=7)
    weekly_posts = db.query(ForumPost).filter(
        ForumPost.class_id == class_id,
        ForumPost.created_at >= week_ago
    ).count()

    # 模拟待完成作业（实际从超星获取）
    pending_homework = 2

    return DashboardStatsResponse(
        total_students=total_students,
        pending_homework=pending_homework,
        pending_defense=pending_defense,
        current_score=current_score or 86.0,  # 模拟值
        pending_audit_resources=pending_resources,
        pending_audit_posts=pending_posts,
        pending_review_defense=pending_defense,
        weekly_forum_posts=weekly_posts
    )


@router.get("/learning-trend")
def get_learning_trend(
    class_id: int = 1,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取学习活跃走势数据"""
    # 模拟最近7天的数据
    dates = []
    values = []
    for i in range(6, -1, -1):
        from datetime import timedelta
        date = datetime.now() - timedelta(days=i)
        dates.append(f"{date.month}月{date.day}日")
        # 模拟签到/活跃数据
        values.append(20 + (6 - i) * 3 + (i % 3) * 5)

    return LearningTrendResponse(dates=dates, values=values)


def get_time_ago(dt: datetime) -> str:
    """计算时间差，返回相对时间字符串"""
    now = datetime.now()
    diff = now - dt

    if diff.total_seconds() < 60:
        return "刚刚"
    elif diff.total_seconds() < 3600:
        minutes = int(diff.total_seconds() / 60)
        return f"{minutes}分钟前"
    elif diff.total_seconds() < 86400:
        hours = int(diff.total_seconds() / 3600)
        return f"{hours}小时前"
    elif diff.days == 1:
        return "昨天"
    elif diff.days < 7:
        return f"{diff.days}天前"
    else:
        return dt.strftime("%Y-%m-%d")


def get_user_class_ids(db: Session, current_user: Optional[SysUser]) -> List[int]:
    """获取用户有权访问的班级ID列表"""
    if not current_user:
        return [1]  # 未登录默认班级

    if current_user.role == "ADMIN":
        # 管理员可访问所有班级
        classes = db.query(EduClassModel).all()
        return [c.id for c in classes]
    elif current_user.role == "TEACHER":
        # 教师可访问自己教授的班级
        classes = db.query(EduClassModel).filter(EduClassModel.teacher_id == current_user.id).all()
        return [c.id for c in classes] if classes else [1]
    else:
        # 学生只能访问自己加入的班级
        class_students = db.query(EduClassStudent).filter(
            EduClassStudent.student_id == current_user.id
        ).all()
        return [cs.class_id for cs in class_students] if class_students else [1]


@router.get("/recent-activities", response_model=RecentActivitiesResponse)
def get_recent_activities(
    class_id: int = 1,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取最近动态（用户级别数据隔离）"""
    # 获取用户有权访问的班级
    allowed_class_ids = get_user_class_ids(db, current_user)

    # 如果请求的class_id不在允许范围内，使用第一个允许的班级
    if class_id not in allowed_class_ids:
        class_id = allowed_class_ids[0] if allowed_class_ids else 1

    activities = []
    now = datetime.now()

    # 1. 获取项目作品上传动态（已审核通过的作品）
    projects = db.query(ResProjectWork).filter(
        ResProjectWork.class_id == class_id,
        ResProjectWork.audit_status == "APPROVED"
    ).order_by(ResProjectWork.created_at.desc()).limit(5).all()

    for p in projects:
        uploader = db.query(SysUser).filter(SysUser.id == p.uploader_id).first()
        activities.append(RecentActivity(
            id=p.id,
            type="upload",
            title=f"{uploader.real_name if uploader else '未知'}上传了项目作品",
            time=p.created_at.isoformat() if p.created_at else now.isoformat(),
            time_ago=get_time_ago(p.created_at) if p.created_at else "未知",
            user_name=uploader.real_name if uploader else None,
            extra={"title": p.title, "category": p.category}
        ))

    # 2. 获取论坛发帖动态
    posts = db.query(ForumPost).filter(
        ForumPost.class_id == class_id,
        ForumPost.audit_status == "APPROVED"
    ).order_by(ForumPost.created_at.desc()).limit(5).all()

    for p in posts:
        author = db.query(SysUser).filter(SysUser.id == p.author_id).first()
        # 计算回复数
        reply_count = db.query(ForumReply).filter(ForumReply.post_id == p.id).count()
        activities.append(RecentActivity(
            id=p.id,
            type="forum",
            title=f"{author.real_name if author else '未知'}发帖获得{reply_count}个回复",
            time=p.created_at.isoformat() if p.created_at else now.isoformat(),
            time_ago=get_time_ago(p.created_at) if p.created_at else "未知",
            user_name=author.real_name if author else None,
            extra={"title": p.title, "reply_count": reply_count}
        ))

    # 3. 获取答辩动态
    defenses = db.query(DefenseFlow).join(
        ResProjectWork, DefenseFlow.project_id == ResProjectWork.id
    ).filter(
        ResProjectWork.class_id == class_id
    ).order_by(DefenseFlow.created_at.desc()).limit(5).all()

    for d in defenses:
        project = db.query(ResProjectWork).filter(ResProjectWork.id == d.project_id).first()
        if project:
            status_text = {
                "组队中": "开始组队",
                "草稿": "提交了草稿",
                "等待评审": "等待评审",
                "打分完成": "通过审核"
            }.get(d.stage, d.stage)
            activities.append(RecentActivity(
                id=d.id,
                type="defense",
                title=f"答辩项目「{project.title}」{status_text}",
                time=d.created_at.isoformat() if d.created_at else now.isoformat(),
                time_ago=get_time_ago(d.created_at) if d.created_at else "未知",
                extra={"stage": d.stage, "score": float(d.final_score) if d.final_score else None}
            ))

    # 4. 获取成绩规则更新动态
    score_rules = db.query(ScoreRule).filter(
        ScoreRule.class_id == class_id
    ).order_by(ScoreRule.updated_at.desc()).limit(3).all()

    for sr in score_rules:
        activities.append(RecentActivity(
            id=sr.id,
            type="score",
            title=f"成绩规则已更新（签到{sr.weight_checkin}%，作业{sr.weight_cx_task}%，答辩{sr.weight_defense}%）",
            time=sr.updated_at.isoformat() if sr.updated_at else now.isoformat(),
            time_ago=get_time_ago(sr.updated_at) if sr.updated_at else "未知",
            extra={"checkin": float(sr.weight_checkin), "task": float(sr.weight_cx_task), "defense": float(sr.weight_defense)}
        ))

    # 5. 获取学习记录动态（测验完成等）- 学生只能看到自己的，教师可看班级
    if current_user and current_user.role == "STUDENT":
        learning_records = db.query(CxLearningRecord).filter(
            CxLearningRecord.class_id == class_id,
            CxLearningRecord.student_id == current_user.id
        ).order_by(CxLearningRecord.sync_time.desc()).limit(3).all()

        for lr in learning_records:
            student = db.query(SysUser).filter(SysUser.id == lr.student_id).first()
            activities.append(RecentActivity(
                id=lr.id,
                type="homework",
                title=f"{student.real_name if student else '学生'}完成了本周测验",
                time=lr.sync_time.isoformat() if lr.sync_time else now.isoformat(),
                time_ago=get_time_ago(lr.sync_time) if lr.sync_time else "未知",
                user_name=student.real_name if student else None,
                extra={"completion_rate": float(lr.task_completion_rate), "quiz_score": float(lr.quiz_avg_score)}
            ))
    else:
        # 教师/管理员可以看到班级的学习记录
        learning_records = db.query(CxLearningRecord).filter(
            CxLearningRecord.class_id == class_id
        ).order_by(CxLearningRecord.sync_time.desc()).limit(3).all()

        for lr in learning_records:
            student = db.query(SysUser).filter(SysUser.id == lr.student_id).first()
            activities.append(RecentActivity(
                id=lr.id,
                type="homework",
                title=f"{student.real_name if student else '学生'}完成了本周测验",
                time=lr.sync_time.isoformat() if lr.sync_time else now.isoformat(),
                time_ago=get_time_ago(lr.sync_time) if lr.sync_time else "未知",
                user_name=student.real_name if student else None,
                extra={"completion_rate": float(lr.task_completion_rate), "quiz_score": float(lr.quiz_avg_score)}
            ))

    # 6. 获取个人通知动态（仅当前用户的，不重复显示已在上面列表中出现的同类活动）
    if current_user:
        user_notifications = db.query(Notification).filter(
            Notification.user_id == current_user.id
        ).order_by(Notification.created_at.desc()).limit(5).all()

        for n in user_notifications:
            # 根据类型转换图标类型
            ntype = "notification"
            if "POST" in n.type or "FORUM" in n.type:
                ntype = "forum"
            elif "WORK" in n.type or "RESOURCE" in n.type:
                ntype = "upload"
            elif "DEFENSE" in n.type:
                ntype = "defense"

            activities.append(RecentActivity(
                id=n.id,
                type=ntype,
                title=n.title,
                time=n.created_at.isoformat(),
                time_ago=get_time_ago(n.created_at),
                user_name=current_user.real_name,
                extra={"content": n.content, "is_personal": True}
            ))

    # 按时间排序，返回最新的limit条
    activities.sort(key=lambda x: x.time, reverse=True)
    return RecentActivitiesResponse(activities=activities[:limit])


@router.get("/teacher-classes", response_model=List[TeacherClassInfo])
def get_teacher_classes(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取当前教师的所有班级列表"""
    if not current_user:
        raise HTTPException(status_code=401, detail="未登录")

    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    if current_user.role == "ADMIN":
        classes = db.query(EduClassModel).all()
    else:
        classes = db.query(EduClassModel).filter(EduClassModel.teacher_id == current_user.id).all()

    result = []
    for cls in classes:
        # 统计学生数
        student_count = db.query(EduClassStudent).filter(EduClassStudent.class_id == cls.id).count()
        # 统计待审核资源数
        pending_resources = db.query(ResProjectWork).filter(
            ResProjectWork.class_id == cls.id,
            ResProjectWork.audit_status == "PENDING"
        ).count()
        # 统计待答辩数
        pending_defense = db.query(DefenseFlow).join(ResProjectWork).filter(
            ResProjectWork.class_id == cls.id,
            DefenseFlow.stage == "等待评审"
        ).count()

        result.append(TeacherClassInfo(
            id=cls.id,
            class_name=cls.name or "未命名班级",
            course_name=(cls.course.name if getattr(cls, "course", None) else "未知课程"),
            semester_name=(cls.semester.name if getattr(cls, "semester", None) else ""),
            student_count=student_count,
            pending_resources=pending_resources,
            pending_defense=pending_defense
        ))

    return result


@router.get("/stats-all-classes")
def get_all_classes_stats(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取教师所有班级的汇总统计数据"""
    if not current_user:
        raise HTTPException(status_code=401, detail="未登录")

    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 获取教师教授的班级
    if current_user.role == "ADMIN":
        classes = db.query(EduClassModel).all()
        class_ids = [c.id for c in classes]
    else:
        classes = db.query(EduClassModel).filter(EduClassModel.teacher_id == current_user.id).all()
        class_ids = [c.id for c in classes] if classes else []

    if not class_ids:
        return DashboardStatsResponse(
            total_students=0,
            pending_homework=0,
            pending_defense=0,
            current_score=0,
            pending_audit_resources=0,
            pending_audit_posts=0,
            pending_review_defense=0,
            weekly_forum_posts=0
        )

    # 汇总统计
    total_students = db.query(EduClassStudent).filter(
        EduClassStudent.class_id.in_(class_ids)
    ).count()

    pending_resources = db.query(ResProjectWork).filter(
        ResProjectWork.class_id.in_(class_ids),
        ResProjectWork.audit_status == "PENDING"
    ).count()

    pending_posts = db.query(ForumPost).filter(
        ForumPost.class_id.in_(class_ids),
        ForumPost.audit_status == "PENDING"
    ).count()

    pending_defense = db.query(DefenseFlow).join(ResProjectWork).filter(
        ResProjectWork.class_id.in_(class_ids),
        DefenseFlow.stage == "等待评审"
    ).count()

    # 本周论坛发帖数
    week_ago = datetime.now() - timedelta(days=7)
    weekly_posts = db.query(ForumPost).filter(
        ForumPost.class_id.in_(class_ids),
        ForumPost.created_at >= week_ago
    ).count()

    return DashboardStatsResponse(
        total_students=total_students,
        pending_homework=0,  # 作业统计需要从超星获取
        pending_defense=pending_defense,
        current_score=0,
        pending_audit_resources=pending_resources,
        pending_audit_posts=pending_posts,
        pending_review_defense=pending_defense,
        weekly_forum_posts=weekly_posts
    )
