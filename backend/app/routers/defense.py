"""
答辩系统API - 简化版
只包含核心功能：答辩安排、组别管理、评委管理、现场管理、评分管理
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File
from sqlalchemy import or_
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Any
from datetime import datetime, date, timedelta
from decimal import Decimal
import json
import io

from backend.app.models.models import (
    SysUser, DefenseFlow, ResProjectWork, EduClass, EduTeam, EduTeamMember,
    DefenseSchedule, DefenseScheduleInvitee, DefenseTeam, DefenseJury, DefenseSession, DefenseJuryScore,
    EduTeamMember, EduCourse, EduClassStudent, get_db
)
from backend.app.routers.auth import get_current_user
from backend.app.utils.cos_utils import get_presigned_url, get_accessible_url
from backend.app.services.notification_service import NotificationService
try:
    from backend.app import socket_service
    from backend.app.socket_service import SocketEvents
except ImportError:
    socket_service = None
    SocketEvents = None


# ==================== 辅助函数 ====================
def _verify_schedule_access(schedule_id: int, current_user: SysUser, db: Session) -> DefenseSchedule:
    """验证用户是否有权访问该答辩安排"""
    schedule = db.query(DefenseSchedule).join(EduClass).filter(
        DefenseSchedule.id == schedule_id,
        or_(
            EduClass.teacher_id == current_user.id,
            DefenseSchedule.host_user_id == current_user.id,
            current_user.role == "ADMIN"
        )
    ).first()
    if not schedule:
        raise HTTPException(status_code=403, detail="无权操作此答辩安排")
    return schedule

router = APIRouter(prefix="/api/v1/defense", tags=["在线答辩"])


# ==================== Pydantic Models ====================
class ScheduleCreate(BaseModel):
    class_id: int
    title: str
    defense_date: Optional[date] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    location: Optional[str] = None
    requirements: Optional[str] = None
    presenting_time: int = 600  # 路演/PPT讲解时长(秒)，默认10分钟
    scoring_time: int = 60     # 评委评分时长(秒)，默认1分钟
    defense_time: int = 300   # 答辩时长(秒)，默认5分钟
    needs_defense: bool = False  # 是否需要答辩环节，默认关闭
    needs_roadshow: bool = True  # 是否需要路演环节，默认开启
    score_dimensions: Optional[List[dict]] = None  # 评分维度 [{"name": "内容完整性", "weight": 40}, ...]


class ScheduleResponse(BaseModel):
    id: int
    class_id: int
    title: str
    defense_date: Optional[date]
    start_time: Optional[str]
    end_time: Optional[str]
    location: Optional[str]
    requirements: Optional[str]
    presenting_time: int
    scoring_time: int
    defense_time: int
    needs_defense: bool
    needs_roadshow: bool
    score_dimensions: Optional[List[dict]] = None
    status: str
    team_count: int = 0
    jury_count: int = 0
    host_user_id: Optional[int] = None
    created_at: datetime


class TeamCreate(BaseModel):
    team_number: int
    work_title: str
    members: List[dict]


class TeamResponse(BaseModel):
    id: int
    schedule_id: int
    team_number: int
    work_title: str
    members: List[dict]
    display_order: int
    status: str
    final_score: Optional[float]
    ppt_url: Optional[str] = None
    pdf_url: Optional[str] = None
    ppt_submitted: bool = False
    leader_id: Optional[int] = None
    apply_status: str = "APPLYING"


class JuryCreate(BaseModel):
    jury_user_id: int
    sort_order: int = 0


class JuryResponse(BaseModel):
    id: int
    schedule_id: int
    jury_user_id: int
    jury_name: str
    sort_order: int
    is_active: bool
    scored_count: int = 0


class SessionResponse(BaseModel):
    id: int
    schedule_id: int
    current_team_index: int
    stage: str
    presenting_end_time: Optional[datetime]
    scoring_end_time: Optional[datetime]
    started_at: datetime


class ScoreCreate(BaseModel):
    team_id: int
    score: float = Field(..., ge=0, le=100)
    comment: Optional[str] = None
    dimension_scores: Optional[List[dict]] = None


class ScoreResponse(BaseModel):
    id: int
    team_id: int
    jury_id: int
    jury_name: str
    score: float
    comment: Optional[str]
    dimension_scores: Optional[List[dict]] = None
    created_at: datetime


class RankingItem(BaseModel):
    team_id: int
    team_number: int
    work_title: str
    scores: List[Optional[float]]
    avg_score: Optional[float]
    rank: int
    is_current: bool


class ScreenDataResponse(BaseModel):
    schedule: dict
    session: Optional[dict]
    current_team: Optional[dict]
    progress: str
    timer: dict
    scoring_progress: dict
    current_score: Optional[float]
    rankings: List[RankingItem]


# ==================== 答辩安排管理 ====================
@router.post("/schedules", response_model=ScheduleResponse)
def create_schedule(
    data: ScheduleCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """创建答辩安排"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    schedule = DefenseSchedule(
        class_id=data.class_id,
        title=data.title,
        defense_date=data.defense_date,
        start_time=data.start_time,
        end_time=data.end_time,
        location=data.location,
        requirements=data.requirements,
        presenting_time=data.presenting_time,
        scoring_time=data.scoring_time,
        defense_time=data.defense_time,
        needs_defense=data.needs_defense,
        needs_roadshow=data.needs_roadshow,
        score_dimensions=json.dumps(data.score_dimensions) if data.score_dimensions else None,
        status="DRAFT",
        host_user_id=current_user.id
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)

    # 自动添加创建者为评委（主持人）
    jury = DefenseJury(
        schedule_id=schedule.id,
        jury_user_id=current_user.id,
        sort_order=0,
        is_active=True
    )
    db.add(jury)
    db.commit()

    return ScheduleResponse(
        id=schedule.id,
        class_id=schedule.class_id,
        title=schedule.title,
        defense_date=schedule.defense_date,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        location=schedule.location,
        requirements=schedule.requirements,
        presenting_time=schedule.presenting_time,
        scoring_time=schedule.scoring_time,
        defense_time=schedule.defense_time,
        needs_defense=schedule.needs_defense,
        needs_roadshow=schedule.needs_roadshow,
        score_dimensions=json.loads(schedule.score_dimensions) if schedule.score_dimensions else None,
        status=schedule.status,
        team_count=0,
        jury_count=0,
        created_at=schedule.created_at
    )


@router.delete("/schedules/{schedule_id}")
def delete_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除答辩安排"""
    # 检查权限：只有创建者或管理员可以删除
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    
    # 检查是否是创建者或管理员
    if current_user.role != 'ADMIN' and schedule.host_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="只有创建者或管理员可以删除")
    
    # 删除关联数据（评委、组别、现场、评分等）
    db.query(DefenseJury).filter(DefenseJury.schedule_id == schedule_id).delete()
    db.query(DefenseTeam).filter(DefenseTeam.schedule_id == schedule_id).delete()
    db.query(DefenseSession).filter(DefenseSession.schedule_id == schedule_id).delete()
    db.query(DefenseJuryScore).filter(
        DefenseJuryScore.session_id.in_(
            db.query(DefenseSession.id).filter(DefenseSession.schedule_id == schedule_id)
        )
    ).delete(synchronize_session=False)
    db.query(DefenseScheduleInvitee).filter(DefenseScheduleInvitee.schedule_id == schedule_id).delete()
    
    # 删除答辩安排
    db.delete(schedule)
    db.commit()
    
    return {"status": "success", "message": "删除成功"}


@router.get("/schedules", response_model=List[ScheduleResponse])
def get_schedules(
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取答辩安排列表 - 带权限过滤"""

    # 权限过滤
    if current_user.role == 'ADMIN':
        # 管理员可以看到所有
        query = db.query(DefenseSchedule)
    elif current_user.role == 'TEACHER':
        # 老师：只能看到自己创建的、或被邀请的、或作为评委被添加的
        invited_ids = []
        jury_ids = []

        # 被邀请参加的答辩
        invitees = db.query(DefenseScheduleInvitee.schedule_id).filter(
            DefenseScheduleInvitee.user_id == current_user.id
        ).all()
        invited_ids = [s[0] for s in invitees]

        # 作为评委被添加的答辩
        juries = db.query(DefenseJury.schedule_id).filter(
            DefenseJury.jury_user_id == current_user.id
        ).all()
        jury_ids = [s[0] for s in juries]

        # 合并所有可访问的ID
        teacher_access_filters = [DefenseSchedule.host_user_id == current_user.id]
        if invited_ids:
            teacher_access_filters.append(DefenseSchedule.id.in_(invited_ids))
        if jury_ids:
            teacher_access_filters.append(DefenseSchedule.id.in_(jury_ids))
        
        query = db.query(DefenseSchedule).filter(or_(*teacher_access_filters))
        
        # 教师传入班级参数时，限制为该班级的答辩（但仍然保留权限过滤）
        if class_id:
            query = query.filter(DefenseSchedule.class_id == class_id)
    elif current_user.role == 'STUDENT':
        # 学生：只能看到自己班级对应的答辩
        # 优先使用 SysUser.class_id，如果没有则通过 EduClassStudent 查找
        student_class_ids = []
        if current_user.class_id:
            student_class_ids.append(current_user.class_id)
        
        # 通过 EduClassStudent 表查找学生关联的所有班级
        class_student_records = db.query(EduClassStudent).filter(
            EduClassStudent.student_id == current_user.id
        ).all()
        for record in class_student_records:
            if record.class_id not in student_class_ids:
                student_class_ids.append(record.class_id)
        
        if student_class_ids:
            query = db.query(DefenseSchedule).filter(
                DefenseSchedule.class_id.in_(student_class_ids)
            )
            # 学生传入班级参数时，限制为该班级
            if class_id:
                query = query.filter(DefenseSchedule.class_id == class_id)
        else:
            return []
    else:
        return []

    if status:
        query = query.filter(DefenseSchedule.status == status)

    schedules = query.order_by(DefenseSchedule.created_at.desc()).all()

    result = []
    for s in schedules:
        team_count = db.query(DefenseTeam).filter(DefenseTeam.schedule_id == s.id).count()
        jury_count = db.query(DefenseJury).filter(DefenseJury.schedule_id == s.id).count()

        result.append(ScheduleResponse(
            id=s.id,
            class_id=s.class_id,
            title=s.title,
            defense_date=s.defense_date,
            start_time=s.start_time,
            end_time=s.end_time,
            location=s.location,
            requirements=s.requirements,
            presenting_time=s.presenting_time or 600,
            scoring_time=s.scoring_time or 60,
            defense_time=s.defense_time or 300,
            needs_defense=s.needs_defense or False,
            needs_roadshow=s.needs_roadshow or True,
            score_dimensions=json.loads(s.score_dimensions) if s.score_dimensions else None,
            status=s.status,
            team_count=team_count,
            jury_count=jury_count,
            host_user_id=s.host_user_id,
            created_at=s.created_at
        ))

    return result


@router.get("/schedules/{schedule_id}", response_model=ScheduleResponse)
def get_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取答辩安排详情"""
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")

    team_count = db.query(DefenseTeam).filter(DefenseTeam.schedule_id == schedule_id).count()
    jury_count = db.query(DefenseJury).filter(DefenseJury.schedule_id == schedule_id).count()

    return ScheduleResponse(
        id=schedule.id,
        class_id=schedule.class_id,
        title=schedule.title,
        defense_date=schedule.defense_date,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        location=schedule.location,
        requirements=schedule.requirements,
        presenting_time=schedule.presenting_time or 600,
        scoring_time=schedule.scoring_time or 60,
        defense_time=schedule.defense_time or 300,
        needs_defense=schedule.needs_defense or False,
        needs_roadshow=schedule.needs_roadshow or True,
        score_dimensions=json.loads(schedule.score_dimensions) if schedule.score_dimensions else None,
        status=schedule.status,
        team_count=team_count,
        jury_count=jury_count,
        host_user_id=schedule.host_user_id,
        created_at=schedule.created_at
    )


@router.put("/schedules/{schedule_id}", response_model=ScheduleResponse)
def update_schedule(
    schedule_id: int,
    data: ScheduleCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """修改答辩安排"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 数据隔离：验证访问权限
    schedule = _verify_schedule_access(schedule_id, current_user, db)

    if schedule.status == "IN_PROGRESS":
        raise HTTPException(status_code=400, detail="只能编辑草稿状态的答辩安排")

    schedule.title = data.title
    schedule.defense_date = data.defense_date
    schedule.start_time = data.start_time
    schedule.end_time = data.end_time
    schedule.location = data.location
    schedule.requirements = data.requirements
    schedule.presenting_time = data.presenting_time
    schedule.scoring_time = data.scoring_time
    schedule.defense_time = data.defense_time
    schedule.needs_defense = data.needs_defense
    schedule.needs_roadshow = data.needs_roadshow
    schedule.score_dimensions = json.dumps(data.score_dimensions) if data.score_dimensions else None

    db.commit()
    db.refresh(schedule)

    return get_schedule(schedule_id, db, current_user)


@router.delete("/schedules/{schedule_id}")
def delete_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除答辩安排"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 数据隔离：验证访问权限
    schedule = _verify_schedule_access(schedule_id, current_user, db)

    if schedule.status == "IN_PROGRESS" and schedule.host_user_id != current_user.id:
        raise HTTPException(status_code=400, detail="正在进行中的答辩无法删除")

    # 删除关联的组别、评委和邀请
    db.query(DefenseTeam).filter(DefenseTeam.schedule_id == schedule_id).delete()
    db.query(DefenseJury).filter(DefenseJury.schedule_id == schedule_id).delete()
    db.query(DefenseScheduleInvitee).filter(DefenseScheduleInvitee.schedule_id == schedule_id).delete()
    db.delete(schedule)
    db.commit()

    return {"status": "success", "message": "删除成功"}


@router.post("/schedules/{schedule_id}/publish")
async def publish_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """发布答辩安排"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 数据隔离：验证访问权限
    schedule = _verify_schedule_access(schedule_id, current_user, db)

    if schedule.status == "IN_PROGRESS":
        raise HTTPException(status_code=400, detail="只能发布草稿状态的答辩安排")

    # 检查是否有组别
    team_count = db.query(DefenseTeam).filter(DefenseTeam.schedule_id == schedule_id).count()

    if team_count == 0:
        raise HTTPException(status_code=400, detail="请先添加答辩组别")

    # 检查是否有评委
    jury_count = db.query(DefenseJury).filter(DefenseJury.schedule_id == schedule_id).count()

    if jury_count == 0:
        raise HTTPException(status_code=400, detail="请先添加至少一名评委")

    schedule.status = "PUBLISHED"
    db.commit()

    # 发送通知给班级学生有新答辩安排
    await NotificationService.notify_new_defense_schedule(db, schedule.class_id, schedule)

    return {"status": "success", "message": "发布成功"}


# ==================== 班级团队接口（从教学团队选择） ====================
class ClassTeamMemberResponse(BaseModel):
    student_id: int
    student_name: Optional[str] = None
    student_username: Optional[str] = None
    role: str


class ClassTeamResponse(BaseModel):
    id: int
    name: str
    leader_name: Optional[str] = None
    member_count: int = 0
    members: List[ClassTeamMemberResponse] = []


@router.get("/class-teams", response_model=List[ClassTeamResponse])
def get_class_teams(
    class_id: int = Query(..., description="班级ID"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取班级的教学团队列表（用于答辩组别选择）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 获取班级的所有教学团队
    teams = db.query(EduTeam).filter(EduTeam.class_id == class_id).all()
    team_ids = [t.id for t in teams]

    # 批量获取团队成员
    all_members = []
    if team_ids:
        all_members = db.query(EduTeamMember).filter(EduTeamMember.team_id.in_(team_ids)).all()

    # 构建成员映射
    members_by_team = {}
    for m in all_members:
        if m.team_id not in members_by_team:
            members_by_team[m.team_id] = []
        members_by_team[m.team_id].append(m)

    # 批量获取学生信息
    all_student_ids = [m.student_id for m in all_members if m.student_id]
    all_students = db.query(SysUser).filter(SysUser.id.in_(all_student_ids)).all() if all_student_ids else []
    student_map = {s.id: s for s in all_students}

    result = []
    for team in teams:
        leader = db.query(SysUser).get(team.leader_id) if team.leader_id else None
        team_members = members_by_team.get(team.id, [])

        member_list = []
        for m in team_members:
            student = student_map.get(m.student_id)
            member_list.append(ClassTeamMemberResponse(
                student_id=m.student_id,
                student_name=student.real_name if student else None,
                student_username=student.username if student else None,
                role=m.role or "MEMBER"
            ))

        result.append(ClassTeamResponse(
            id=team.id,
            name=team.name,
            leader_name=leader.real_name if leader else None,
            member_count=len(member_list),
            members=member_list
        ))

    return result


# ==================== 组别管理 ====================
@router.get("/schedules/{schedule_id}/teams", response_model=List[TeamResponse])
def get_teams(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取组别列表"""
    teams = db.query(DefenseTeam).filter(
        DefenseTeam.schedule_id == schedule_id
    ).order_by(DefenseTeam.display_order, DefenseTeam.team_number).all()

    result = []
    for t in teams:
        members_list = json.loads(t.members) if t.members and t.members.strip() else []
        # 获取评分
        scores = []
        session = db.query(DefenseSession).filter(DefenseSession.schedule_id == schedule_id).first()
        if session:
            jury_scores = db.query(DefenseJuryScore).filter(
                DefenseJuryScore.session_id == session.id,
                DefenseJuryScore.team_id == t.id
            ).all()
            for js in jury_scores:
                scores.append(float(js.score) if js.score else None)

        result.append(TeamResponse(
            id=t.id,
            schedule_id=t.schedule_id,
            team_number=t.team_number,
            work_title=t.work_title,
            members=members_list,
            display_order=t.display_order,
            status=t.status,
            final_score=float(t.final_score) if t.final_score else None,
            ppt_url=get_accessible_url(t.ppt_url) if t.ppt_url else None,
            pdf_url=get_accessible_url(t.pdf_url) if t.pdf_url else None,
            ppt_submitted=t.ppt_submitted or False,
            leader_id=t.leader_id,
            apply_status=t.apply_status or "APPLYING"
        ))

    return result


@router.post("/schedules/{schedule_id}/teams")
def create_team(
    schedule_id: int,
    data: TeamCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """添加组别"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 数据隔离：验证访问权限
    schedule = _verify_schedule_access(schedule_id, current_user, db)

    if schedule.status == "IN_PROGRESS":
        raise HTTPException(status_code=400, detail="只能编辑草稿状态的答辩安排")

    # 检查组号是否重复
    existing = db.query(DefenseTeam).filter(
        DefenseTeam.schedule_id == schedule_id,
        DefenseTeam.team_number == data.team_number
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"组号 {data.team_number} 已存在")

    team = DefenseTeam(
        schedule_id=schedule_id,
        team_number=data.team_number,
        work_title=data.work_title,
        members=json.dumps(data.members, ensure_ascii=False),
        display_order=data.team_number,
        status="PENDING",
        apply_status="APPROVED"  # 手动创建的队伍不需要申请流程
    )
    db.add(team)
    db.commit()
    db.refresh(team)

    return {"id": team.id, "status": "success"}


@router.put("/teams/{team_id}")
def update_team(
    team_id: int,
    data: TeamCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """修改组别"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    team = db.query(DefenseTeam).filter(DefenseTeam.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="组别不存在")

    # 数据隔离：验证访问权限
    schedule = _verify_schedule_access(team.schedule_id, current_user, db)

    if schedule and schedule.status != "DRAFT":
        raise HTTPException(status_code=400, detail="只能编辑草稿状态的答辩安排")

    team.work_title = data.work_title
    team.members = json.dumps(data.members, ensure_ascii=False)
    db.commit()

    return {"status": "success"}


@router.delete("/teams/{team_id}")
def delete_team(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除组别"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    team = db.query(DefenseTeam).filter(DefenseTeam.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="组别不存在")

    # 数据隔离：验证访问权限
    schedule = _verify_schedule_access(team.schedule_id, current_user, db)

    if schedule and schedule.status != "DRAFT":
        raise HTTPException(status_code=400, detail="只能编辑草稿状态的答辩安排")

    db.delete(team)
    db.commit()

    return {"status": "success", "message": "删除成功"}


@router.put("/teams/{team_id}/order")
def update_team_order(
    team_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """更新组别顺序"""
    print(f"[DEBUG] update_team_order called: team_id={team_id}, data={data}")  # 调试日志
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    team = db.query(DefenseTeam).filter(DefenseTeam.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="组别不存在")
    
    team.display_order = data.get('display_order', team.team_number)
    db.commit()
    
    return {"status": "success"}


@router.put("/teams/reorder")
def reorder_teams(
    data: dict,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """批量重排序组别"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    schedule_id = data.get('schedule_id')
    teams_data = data.get('teams', [])
    
    if not schedule_id:
        raise HTTPException(status_code=400, detail="缺少schedule_id")
    
    for item in teams_data:
        team = db.query(DefenseTeam).filter(
            DefenseTeam.id == item.get('id')
        ).first()
        if team:
            team.display_order = item.get('display_order', team.team_number)
    
    db.commit()
    
    return {"status": "success"}


# ==================== 批量导入组别 ====================
@router.post("/schedules/{schedule_id}/teams/import")
async def import_teams(
    schedule_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """批量导入组别（Excel）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    if schedule.status == "IN_PROGRESS":
        raise HTTPException(status_code=400, detail="只能编辑草稿状态的答辩安排")

    # 读取文件内容
    content = await file.read()

    # 尝试使用openpyxl读取Excel
    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(content))
        ws = wb.active

        # 获取表头
        headers = []
        for cell in ws[1]:
            headers.append(cell.value)

        # 查找关键列
        team_number_idx = None
        work_title_idx = None
        member_name_idxs = []
        member_id_idxs = []

        for i, h in enumerate(headers):
            h_str = str(h).strip() if h else ""
            if "组号" in h_str:
                team_number_idx = i
            elif "作品" in h_str:
                work_title_idx = i
            elif "成员" in h_str and "姓名" in h_str:
                member_name_idxs.append(i)
            elif "成员" in h_str and "学号" in h_str:
                member_id_idxs.append(i)

        if team_number_idx is None or work_title_idx is None:
            return {"success": False, "message": "Excel格式不正确，需要包含'组号'和'作品名称'列"}

        imported_count = 0
        failed_rows = []
        teams_result = []
        imported_teams = []  # 用于存储导入的队伍以便后续发送通知

        # 遍历数据行
        for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
            try:
                team_number = row[team_number_idx].value
                work_title = row[work_title_idx].value

                if not team_number or not work_title:
                    failed_rows.append({"row": row_idx, "reason": "组号或作品名称为空"})
                    continue

                # 解析成员
                members = []
                leader_id = None
                for name_idx, id_idx in zip(member_name_idxs, member_id_idxs):
                    name = row[name_idx].value if name_idx < len(row) else None
                    student_id = row[id_idx].value if id_idx < len(row) else None
                    if name:
                        # 尝试匹配系统学生
                        user = None
                        if student_id:
                            user = db.query(SysUser).filter(
                                SysUser.student_id == str(student_id),
                                SysUser.role == "STUDENT"
                            ).first()

                        member_data = {
                            "user_id": user.id if user else None,
                            "name": str(name).strip(),
                            "student_id": str(student_id).strip() if student_id else None
                        }
                        members.append(member_data)
                        # 第一个有user_id的成员设为组长
                        if user and leader_id is None:
                            leader_id = user.id

                # 检查组号是否重复
                existing = db.query(DefenseTeam).filter(
                    DefenseTeam.schedule_id == schedule_id,
                    DefenseTeam.team_number == team_number
                ).first()

                if existing:
                    failed_rows.append({"row": row_idx, "reason": f"组号 {team_number} 已存在"})
                    continue

                team = DefenseTeam(
                    schedule_id=schedule_id,
                    team_number=int(team_number),
                    work_title=str(work_title).strip(),
                    members=json.dumps(members, ensure_ascii=False),
                    display_order=int(team_number),
                    status="PENDING",
                    leader_id=leader_id,
                    apply_status="APPROVED"  # 批量导入的队伍直接通过
                )
                db.add(team)
                db.flush()  # 获取team.id
                imported_count += 1

                teams_result.append({
                    "team_number": team_number,
                    "work_title": work_title,
                    "members": members,
                    "matched": any(m.get("user_id") for m in members),
                    "leader_id": leader_id
                })

                # 记录需要发送通知的队伍
                if leader_id and not any(m.get("user_id") for m in members if m.get("user_id") == leader_id):
                    # 如果组长user_id不在members中，不发送通知
                    pass
                else:
                    imported_teams.append({
                        "team_id": team.id,
                        "leader_id": leader_id,
                        "work_title": work_title,
                        "has_ppt": False  # 批量导入时肯定没有PPT
                    })

            except Exception as e:
                failed_rows.append({"row": row_idx, "reason": str(e)})

        db.commit()

        # 发送PPT提交提醒通知
        for team_info in imported_teams:
            if team_info["leader_id"]:
                try:
                    await NotificationService.notify_ppt_submission_reminder(
                        db,
                        team_info["leader_id"],
                        team_info["team_id"],
                        team_info["work_title"],
                        schedule_id
                    )
                except Exception as e:
                    print(f"发送PPT提醒通知失败: {e}")

        return {
            "success": True,
            "imported_count": imported_count,
            "failed_count": len(failed_rows),
            "teams": teams_result,
            "failed_rows": failed_rows,
            "notifications_sent": len(imported_teams)
        }

    except ImportError:
        return {"success": False, "message": "需要安装 openpyxl 库来读取Excel文件"}
    except Exception as e:
        return {"success": False, "message": f"读取文件失败: {str(e)}"}


# ==================== 邀请管理 ====================
@router.get("/schedules/{schedule_id}/invites")
def get_invites(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取受邀老师列表"""
    invites = db.query(DefenseScheduleInvitee).filter(
        DefenseScheduleInvitee.schedule_id == schedule_id
    ).all()

    result = []
    for inv in invites:
        user = db.query(SysUser).filter(SysUser.id == inv.user_id).first()
        result.append({
            "id": inv.id,
            "schedule_id": inv.schedule_id,
            "user_id": inv.user_id,
            "user_name": user.real_name if user else f"用户{inv.user_id}",
            "created_at": inv.created_at.isoformat() if inv.created_at else None
        })

    return result


@router.post("/schedules/{schedule_id}/invites")
def create_invite(
    schedule_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """邀请老师参与答辩"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")

    user_id = data.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="请选择要邀请的老师")

    # 检查是否已经邀请
    existing = db.query(DefenseScheduleInvitee).filter(
        DefenseScheduleInvitee.schedule_id == schedule_id,
        DefenseScheduleInvitee.user_id == user_id
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="该老师已被邀请")

    # 创建邀请
    invite = DefenseScheduleInvitee(
        schedule_id=schedule_id,
        user_id=user_id
    )
    db.add(invite)
    db.commit()

    return {"status": "success", "message": "邀请成功", "id": invite.id}


@router.delete("/invites/{invite_id}")
def delete_invite(
    invite_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """取消邀请"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    invite = db.query(DefenseScheduleInvitee).filter(DefenseScheduleInvitee.id == invite_id).first()
    if not invite:
        raise HTTPException(status_code=404, detail="邀请记录不存在")

    db.delete(invite)
    db.commit()

    return {"status": "success", "message": "取消邀请成功"}


# ==================== 评委管理 ====================
@router.get("/schedules/{schedule_id}/juries", response_model=List[JuryResponse])
def get_juries(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取评委列表"""
    juries = db.query(DefenseJury).filter(
        DefenseJury.schedule_id == schedule_id
    ).order_by(DefenseJury.sort_order).all()

    # 获取已评分数量
    session = db.query(DefenseSession).filter(DefenseSession.schedule_id == schedule_id).first()

    result = []
    for j in juries:
        jury_user = db.query(SysUser).filter(SysUser.id == j.jury_user_id).first()
        scored_count = 0
        if session:
            scored_count = db.query(DefenseJuryScore).filter(
                DefenseJuryScore.session_id == session.id,
                DefenseJuryScore.jury_id == j.jury_user_id
            ).count()

        result.append(JuryResponse(
            id=j.id,
            schedule_id=j.schedule_id,
            jury_user_id=j.jury_user_id,
            jury_name=jury_user.real_name if jury_user else f"用户{j.jury_user_id}",
            sort_order=j.sort_order,
            is_active=j.is_active,
            scored_count=scored_count
        ))

    return result


@router.post("/schedules/{schedule_id}/juries")
async def create_jury(
    schedule_id: int,
    data: JuryCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """添加评委"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    if schedule.status == "IN_PROGRESS":
        raise HTTPException(status_code=400, detail="只能编辑草稿状态的答辩安排")

    # 检查用户是否存在
    user = db.query(SysUser).filter(SysUser.id == data.jury_user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    # 检查是否已添加
    existing = db.query(DefenseJury).filter(
        DefenseJury.schedule_id == schedule_id,
        DefenseJury.jury_user_id == data.jury_user_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该评委已添加")

    jury = DefenseJury(
        schedule_id=schedule_id,
        jury_user_id=data.jury_user_id,
        sort_order=data.sort_order,
        is_active=True
    )
    db.add(jury)
    db.commit()
    db.refresh(jury)

    # 通知前端刷新
    if socket_service and SocketEvents:
        await socket_service.broadcast_to_class(
            schedule_id,
            SocketEvents.DEFENSE_UPDATE,
            {"schedule_id": schedule_id, "action": "jury_added", "jury_id": jury.id}
        )

    return {"id": jury.id, "status": "success"}


@router.delete("/juries/{jury_id}")
async def delete_jury(
    jury_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除评委"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    jury = db.query(DefenseJury).filter(DefenseJury.id == jury_id).first()
    if not jury:
        raise HTTPException(status_code=404, detail="评委不存在")

    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == jury.schedule_id).first()
    if schedule and schedule.status != "DRAFT":
        raise HTTPException(status_code=400, detail="只能编辑草稿状态的答辩安排")

    db.delete(jury)
    db.commit()

    # 通知前端刷新
    if socket_service and SocketEvents:
        await socket_service.broadcast_to_class(
            jury.schedule_id,
            SocketEvents.DEFENSE_UPDATE,
            {"schedule_id": jury.schedule_id, "action": "jury_deleted", "jury_id": jury_id}
        )

    return {"status": "success", "message": "删除成功"}


# ==================== 答辩现场管理 ====================
@router.post("/schedules/{schedule_id}/session")
async def create_session(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """开启答辩现场"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")

    # 检查是否已有现场
    existing = db.query(DefenseSession).filter(DefenseSession.schedule_id == schedule_id).first()
    if existing:
        if existing.stage == "FINISHED":
            # FINISHED 状态：完整重置
            db.query(DefenseTeam).filter(DefenseTeam.schedule_id == schedule_id).update(
                {"status": "PENDING", "final_score": None}
            )
            db.commit()
            db.query(DefenseJuryScore).filter(
                DefenseJuryScore.session_id == existing.id
            ).delete(synchronize_session=False)
            db.commit()
            existing.stage = "WAITING"
            existing.current_team_index = 0
            existing.presenting_end_time = None
            existing.scoring_end_time = None
            db.commit()
            schedule.status = "IN_PROGRESS"
            db.commit()
        
        return get_session(existing.id, db, current_user)

    if schedule.status != "PUBLISHED" and schedule.status != "IN_PROGRESS":
        raise HTTPException(status_code=400, detail="只能开启已发布的答辩")

    db.query(DefenseTeam).filter(DefenseTeam.schedule_id == schedule_id).update(
        {"status": "PENDING", "final_score": None}
    )
    db.commit()

    # 创建现场
    session = DefenseSession(
        schedule_id=schedule_id,
        current_team_index=0,
        stage="PRESENTING"
    )
    db.add(session)

    # 更新答辩安排状态
    schedule.status = "IN_PROGRESS"

    # 更新第一个组别状态
    first_team = db.query(DefenseTeam).filter(
        DefenseTeam.schedule_id == schedule_id
    ).order_by(DefenseTeam.team_number).first()
    if first_team:
        first_team.status = "PRESENTING"

    db.commit()
    db.refresh(session)

    # 自动开始计时（答辩陈述阶段）
    if session.stage == "PRESENTING":
        # PPT讲解/路演始终使用 presenting_time；答辩环节使用 defense_time（见后续处理）
        duration = schedule.presenting_time if schedule and schedule.presenting_time else 600
        session.presenting_end_time = datetime.now() + timedelta(seconds=duration)
        db.commit()
        db.refresh(session)

    # 通知前端
    if socket_service and SocketEvents:
        await socket_service.broadcast_to_class(
            schedule_id,
            SocketEvents.DEFENSE_UPDATE,
            {"session_id": session.id, "action": "started"}
        )

    return get_session(session.id, db, current_user)


@router.get("/sessions/{session_id}")
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取现场状态"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")

    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == session.schedule_id).first()

    # 获取当前组别
    teams = db.query(DefenseTeam).filter(
        DefenseTeam.schedule_id == session.schedule_id
    ).order_by(DefenseTeam.team_number).all()

    current_team = None
    if session.current_team_index < len(teams):
        current_team = teams[session.current_team_index]

    # 获取评委评分
    scoring_progress = {"total": 0, "scored": 0, "scores": []}
    juries = db.query(DefenseJury).filter(
        DefenseJury.schedule_id == session.schedule_id,
        DefenseJury.is_active == True
    ).all()
    scoring_progress["total"] = len(juries)

    if current_team:
        for jury in juries:
            score_record = db.query(DefenseJuryScore).filter(
                DefenseJuryScore.session_id == session.id,
                DefenseJuryScore.team_id == current_team.id,
                DefenseJuryScore.jury_id == jury.jury_user_id
            ).first()

            jury_user = db.query(SysUser).filter(SysUser.id == jury.jury_user_id).first()
            scoring_progress["scores"].append({
                "jury_name": jury_user.real_name if jury_user else f"评委{jury.jury_user_id}",
                "score": float(score_record.score) if score_record and score_record.score else None,
                "comment": score_record.comment if score_record else None
            })
            if score_record and score_record.score:
                scoring_progress["scored"] += 1

    # 计时器状态
    timer = {"running": False, "remaining": 0, "end_time": None}
    if session.stage in ["PRESENTING", "DEFENSE"] and session.presenting_end_time:
        diff = (session.presenting_end_time - datetime.now()).total_seconds()
        if diff > 0:
            timer["running"] = True
            timer["remaining"] = int(diff)
            timer["end_time"] = session.presenting_end_time.isoformat()
    elif session.stage == "JURY" and session.scoring_end_time:
        diff = (session.scoring_end_time - datetime.now()).total_seconds()
        if diff > 0:
            timer["running"] = True
            timer["remaining"] = int(diff)
            timer["end_time"] = session.scoring_end_time.isoformat()

    return {
        "id": session.id,
        "schedule_id": session.schedule_id,
        "current_team_index": session.current_team_index,
        "stage": session.stage,
        "presenting_end_time": session.presenting_end_time.isoformat() if session.presenting_end_time else None,
        "scoring_end_time": session.scoring_end_time.isoformat() if session.scoring_end_time else None,
        "started_at": session.started_at.isoformat(),
        "current_team": {
            "id": current_team.id,
            "team_number": current_team.team_number,
            "work_title": current_team.work_title,
            "members": json.loads(current_team.members) if current_team.members and current_team.members.strip() else []
        } if current_team else None,
        "teams_count": len(teams),
        "timer": timer,
        "scoring_progress": scoring_progress
    }


@router.post("/sessions/{session_id}/stage")
async def change_stage(
    session_id: int,
    stage: str,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """切换阶段"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")

    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == session.schedule_id).first()

    if stage not in ["PRESENTING", "DEFENSE", "JURY", "FINISHED"]:
        raise HTTPException(status_code=400, detail="无效的阶段")

    old_stage = session.stage
    
    # 如果是从FINISHED重新开始路演，清除所有评分数据
    if old_stage == "FINISHED" and stage == "PRESENTING":
        db.query(DefenseTeam).filter(DefenseTeam.schedule_id == session.schedule_id).update(
            {"status": "PENDING", "final_score": None}
        )
        db.commit()
        db.query(DefenseJuryScore).filter(
            DefenseJuryScore.session_id == session.id
        ).delete(synchronize_session=False)
        db.commit()
    
    session.stage = stage

    # 获取当前组别
    teams = db.query(DefenseTeam).filter(
        DefenseTeam.schedule_id == session.schedule_id
    ).order_by(DefenseTeam.team_number).all()

    if session.current_team_index < len(teams):
        current_team = teams[session.current_team_index]

        if stage == "PRESENTING":
            current_team.status = "PRESENTING"
            # 清除评分结束时间
            session.scoring_end_time = None
        elif stage == "DEFENSE":
            current_team.status = "DEFENSE"
        elif stage == "JURY":
            current_team.status = "SCORED"
        elif stage == "FINISHED":
            current_team.status = "FINISHED"

    # 如果是结束，更新答辩安排状态
    if stage == "FINISHED":
        session.ended_at = datetime.now()
        if schedule:
            schedule.status = "FINISHED"
    # 自动开始下一阶段计时
    elif stage == "PRESENTING":
        # PPT讲解/路演始终使用 presenting_time
        duration = schedule.presenting_time if schedule and schedule.presenting_time else 600
        session.presenting_end_time = datetime.now() + timedelta(seconds=duration)
    elif stage == "DEFENSE":
        # 答辩环节使用 defense_time
        duration = schedule.defense_time if schedule and schedule.defense_time else 300
        session.presenting_end_time = datetime.now() + timedelta(seconds=duration)
    elif stage == "JURY":
        duration = schedule.scoring_time if schedule else 60
        session.scoring_end_time = datetime.now() + timedelta(seconds=duration)

    db.commit()

    # 通知前端
    if socket_service and SocketEvents:
        await socket_service.broadcast_to_class(
            session.schedule_id,
            SocketEvents.DEFENSE_UPDATE,
            {"stage": stage, "old_stage": old_stage, "action": "stage_changed"}
        )

    return {"stage": stage, "status": "success"}


@router.post("/sessions/{session_id}/next-team")
async def next_team(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """下一组"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")

    # 获取所有组别
    teams = db.query(DefenseTeam).filter(
        DefenseTeam.schedule_id == session.schedule_id
    ).order_by(DefenseTeam.team_number).all()

    if not teams:
        raise HTTPException(status_code=400, detail="没有组别")

    # 更新当前组别状态
    if session.current_team_index < len(teams):
        current_team = teams[session.current_team_index]
        current_team.status = "FINISHED"

        # 计算最终得分
        scores = db.query(DefenseJuryScore).filter(
            DefenseJuryScore.session_id == session.id,
            DefenseJuryScore.team_id == current_team.id
        ).all()

        if scores:
            total = sum(float(s.score) for s in scores if s.score)
            count = len([s for s in scores if s.score])
            current_team.final_score = total / count if count > 0 else 0

    # 移动到下一组
    session.current_team_index += 1
    session.stage = "PRESENTING"
    session.presenting_end_time = None
    session.scoring_end_time = None

    # 如果还有下一组
    if session.current_team_index < len(teams):
        next_team = teams[session.current_team_index]
        next_team.status = "PRESENTING"
    else:
        # 全部完成
        session.stage = "FINISHED"
        session.ended_at = datetime.now()

        schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == session.schedule_id).first()
        if schedule:
            schedule.status = "FINISHED"

    db.commit()

    # 获取当前组别信息
    current_team_data = None
    if session.current_team_index < len(teams):
        t = teams[session.current_team_index]
        current_team_data = {
            "id": t.id,
            "team_number": t.team_number,
            "work_title": t.work_title,
            "members": json.loads(t.members) if t.members else []
        }

    return {
        "current_team_index": session.current_team_index,
        "stage": session.stage,
        "current_team": current_team_data,
        "teams_count": len(teams)
    }


# ==================== 计时器管理 ====================
@router.post("/sessions/{session_id}/timer/start")
async def start_timer(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """开始计时"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")

    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == session.schedule_id).first()

    # 根据当前阶段设置结束时间
    if session.stage == "PRESENTING":
        # PPT讲解/路演始终使用 presenting_time
        duration = schedule.presenting_time if schedule and schedule.presenting_time else 600
        session.presenting_end_time = datetime.now() + timedelta(seconds=duration)
    elif session.stage == "DEFENSE":
        # 答辩环节使用 defense_time
        duration = schedule.defense_time if schedule and schedule.defense_time else 300
        session.presenting_end_time = datetime.now() + timedelta(seconds=duration)
    elif session.stage == "JURY":
        duration = schedule.scoring_time if schedule else 60
        session.scoring_end_time = datetime.now() + timedelta(seconds=duration)

    db.commit()

    # 通知前端
    end_time = session.presenting_end_time or session.scoring_end_time
    if socket_service and SocketEvents:
        await socket_service.broadcast_to_class(
            session.schedule_id,
            SocketEvents.DEFENSE_UPDATE,
            {
                "end_time": end_time.isoformat() if end_time else None,
                "action": "timer_started"
            }
        )

    return {"status": "success", "end_time": end_time}


@router.post("/sessions/{session_id}/timer/stop")
async def stop_timer(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """停止计时"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")

    if session.stage == "PRESENTING":
        session.presenting_end_time = None
    elif session.stage == "DEFENSE":
        session.presenting_end_time = None
    elif session.stage == "JURY":
        session.scoring_end_time = None

    db.commit()

    # 通知前端
    if socket_service:
        await socket_service.broadcast_to_class(
            session.schedule_id,
            SocketEvents.DEFENSE_UPDATE,
            {"action": "timer_stopped"}
        )

    return {"status": "success"}


@router.post("/sessions/{session_id}/timer/pause")
async def pause_timer(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """暂停计时"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")

    # 计算当前剩余时间
    remaining = 0
    if session.stage == "PRESENTING" and session.presenting_end_time:
        remaining = max(0, int((session.presenting_end_time - datetime.now()).total_seconds()))
        session.presenting_remaining = remaining  # 保存剩余时间
        session.presenting_end_time = None
    elif session.stage == "DEFENSE" and session.presenting_end_time:
        remaining = max(0, int((session.presenting_end_time - datetime.now()).total_seconds()))
        session.presenting_remaining = remaining  # 保存剩余时间
        session.presenting_end_time = None
    elif session.stage == "JURY" and session.scoring_end_time:
        remaining = max(0, int((session.scoring_end_time - datetime.now()).total_seconds()))
        session.scoring_remaining = remaining  # 保存剩余时间
        session.scoring_end_time = None

    db.commit()

    # 通知前端
    if socket_service:
        await socket_service.broadcast_to_class(
            session.schedule_id,
            SocketEvents.DEFENSE_UPDATE,
            {"action": "timer_paused", "remaining": remaining}
        )

    return {"status": "success", "remaining": remaining}


@router.post("/sessions/{session_id}/timer/resume")
async def resume_timer(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """恢复计时"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")

    # 根据之前保存的剩余时间恢复
    if session.stage == "PRESENTING" and session.presenting_remaining:
        session.presenting_end_time = datetime.now() + timedelta(seconds=session.presenting_remaining)
        remaining = session.presenting_remaining
        session.presenting_remaining = None
    elif session.stage == "DEFENSE" and session.presenting_remaining:
        session.presenting_end_time = datetime.now() + timedelta(seconds=session.presenting_remaining)
        remaining = session.presenting_remaining
        session.presenting_remaining = None
    elif session.stage == "JURY" and session.scoring_remaining:
        session.scoring_end_time = datetime.now() + timedelta(seconds=session.scoring_remaining)
        remaining = session.scoring_remaining
        session.scoring_remaining = None
    else:
        remaining = 0

    db.commit()

    end_time = session.presenting_end_time or session.scoring_end_time

    # 通知前端
    if socket_service:
        await socket_service.broadcast_to_class(
            session.schedule_id,
            SocketEvents.DEFENSE_UPDATE,
            {"action": "timer_resumed", "end_time": end_time.isoformat() if end_time else None}
        )

    return {"status": "success", "end_time": end_time}


# ==================== 评分管理 ====================
@router.post("/sessions/{session_id}/scores", response_model=ScoreResponse)
async def submit_score(
    session_id: int,
    data: ScoreCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """提交评分 - 评委或教师"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")
    
    # 检查是否是评委或教师
    is_jury = db.query(DefenseJury).filter(
        DefenseJury.schedule_id == session.schedule_id,
        DefenseJury.jury_user_id == current_user.id
    ).first() is not None
    
    if current_user.role not in ["TEACHER", "ADMIN"] and not is_jury:
        raise HTTPException(status_code=403, detail="权限不足")

    if session.stage != "JURY":
        raise HTTPException(status_code=400, detail="当前不是评分阶段")

    # 检查组别是否存在
    team = db.query(DefenseTeam).filter(DefenseTeam.id == data.team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="组别不存在")

    # 获取评委用户
    # 教师代为评分，所以jury_id使用当前用户
    jury_id = current_user.id

    # 检查是否已有评分
    existing = db.query(DefenseJuryScore).filter(
        DefenseJuryScore.session_id == session.id,
        DefenseJuryScore.team_id == data.team_id,
        DefenseJuryScore.jury_id == jury_id
    ).first()

    if existing:
        existing.score = data.score
        existing.comment = data.comment
        existing.dimension_scores = json.dumps(data.dimension_scores) if data.dimension_scores else None
        db.commit()
        db.refresh(existing)
    else:
        score_record = DefenseJuryScore(
            session_id=session.id,
            team_id=data.team_id,
            jury_id=jury_id,
            score=data.score,
            comment=data.comment,
            dimension_scores=json.dumps(data.dimension_scores) if data.dimension_scores else None
        )
        db.add(score_record)
        db.commit()
        db.refresh(score_record)
        existing = score_record

    # 更新组的final_score（所有评委的平均分）
    all_scores = db.query(DefenseJuryScore).filter(
        DefenseJuryScore.session_id == session.id,
        DefenseJuryScore.team_id == data.team_id,
        DefenseJuryScore.score.isnot(None)
    ).all()
    if all_scores:
        total = sum(float(s.score) for s in all_scores)
        team.final_score = total / len(all_scores)
        db.commit()

    # 通知前端 - 同时发送到 class_id 和 schedule_id
    if socket_service and SocketEvents:
        schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == session.schedule_id).first()
        if schedule:
            # 发送到 class_id 房间
            await socket_service.broadcast_to_class(
                schedule.class_id,
                SocketEvents.DEFENSE_UPDATE,
                {"schedule_id": session.schedule_id, "session_id": session.id, "team_id": data.team_id, "action": "score_submitted"}
            )
            # 同时发送到 schedule_id 房间（用于大屏端）
            await socket_service.broadcast_to_class(
                session.schedule_id,
                SocketEvents.DEFENSE_UPDATE,
                {"schedule_id": session.schedule_id, "session_id": session.id, "team_id": data.team_id, "action": "score_submitted"}
            )

    return ScoreResponse(
        id=existing.id,
        team_id=existing.team_id,
        jury_id=existing.jury_id,
        jury_name=current_user.real_name,
        score=float(existing.score) if existing.score else 0,
        comment=existing.comment,
        dimension_scores=json.loads(existing.dimension_scores) if existing.dimension_scores else None,
        created_at=existing.created_at
    )


@router.get("/sessions/{session_id}/scores")
def get_scores(
    session_id: int,
    team_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取评分列表"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")

    query = db.query(DefenseJuryScore).filter(DefenseJuryScore.session_id == session.id)

    if team_id:
        query = query.filter(DefenseJuryScore.team_id == team_id)

    scores = query.all()

    result = []
    for s in scores:
        jury_user = db.query(SysUser).filter(SysUser.id == s.jury_id).first()
        result.append({
            "id": s.id,
            "team_id": s.team_id,
            "jury_id": s.jury_id,
            "jury_name": jury_user.real_name if jury_user else f"评委{s.jury_id}",
            "score": float(s.score) if s.score is not None else None,
            "comment": s.comment,
            "created_at": s.created_at.isoformat() if s.created_at else None
        })

    return result


@router.get("/sessions/{session_id}/rankings", response_model=List[RankingItem])
def get_rankings(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取实时排名"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="现场不存在")

    # 获取所有组别
    teams = db.query(DefenseTeam).filter(
        DefenseTeam.schedule_id == session.schedule_id
    ).order_by(DefenseTeam.team_number).all()

    rankings = []
    team_scores = []

    for team in teams:
        # 获取评分
        scores = db.query(DefenseJuryScore).filter(
            DefenseJuryScore.session_id == session.id,
            DefenseJuryScore.team_id == team.id
        ).all()

        score_list = [float(s.score) if s.score is not None else None for s in scores]
        valid_scores = [s for s in scores if s.score is not None]
        avg_score = sum(float(s.score) for s in valid_scores) / len(valid_scores) if valid_scores else None

        team_scores.append({
            "team_id": team.id,
            "team_number": team.team_number,
            "work_title": team.work_title,
            "scores": score_list,
            "avg_score": avg_score
        })

    # 排序
    team_scores.sort(key=lambda x: x["avg_score"] or 0, reverse=True)

    # 添加排名
    for i, t in enumerate(team_scores):
        rankings.append(RankingItem(
            team_id=t["team_id"],
            team_number=t["team_number"],
            work_title=t["work_title"],
            scores=t["scores"],
            avg_score=t["avg_score"],
            rank=i + 1,
            is_current=(t["team_id"] == teams[session.current_team_index].id) if session.current_team_index < len(teams) else False
        ))

    return rankings


# ==================== 大屏数据 ====================
@router.get("/screen/{schedule_id}")
def get_screen_data(
    schedule_id: int,
    db: Session = Depends(get_db)
):
    """获取大屏数据（无需登录）"""
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")

    # 获取现场
    session = db.query(DefenseSession).filter(DefenseSession.schedule_id == schedule_id).first()

    # 获取所有组别
    teams = db.query(DefenseTeam).filter(
        DefenseTeam.schedule_id == schedule_id
    ).order_by(DefenseTeam.team_number).all()

    # 当前组别
    current_team = None
    if session and session.current_team_index < len(teams):
        current_team = teams[session.current_team_index]

    # 进度
    progress = ""
    if session:
        progress = f"第 {session.current_team_index + 1} 组 / 共 {len(teams)} 组"
    else:
        progress = f"共 {len(teams)} 组"

    # 计时器
    timer = {"running": False, "remaining": 0}
    if session:
        if session.stage in ["PRESENTING", "DEFENSE"] and session.presenting_end_time:
            diff = (session.presenting_end_time - datetime.now()).total_seconds()
            if diff > 0:
                timer["running"] = True
                timer["remaining"] = int(diff)
        elif session.stage == "JURY" and session.scoring_end_time:
            diff = (session.scoring_end_time - datetime.now()).total_seconds()
            if diff > 0:
                timer["running"] = True
                timer["remaining"] = int(diff)

    # 评分进度
    scoring_progress = {"total": 0, "scored": 0}
    current_score = None

    if session and current_team:
        juries = db.query(DefenseJury).filter(
            DefenseJury.schedule_id == schedule_id,
            DefenseJury.is_active == True
        ).all()
        scoring_progress["total"] = len(juries)

        scores = db.query(DefenseJuryScore).filter(
            DefenseJuryScore.session_id == session.id,
            DefenseJuryScore.team_id == current_team.id
        ).all()

        scored = [s for s in scores if s.score]
        scoring_progress["scored"] = len(scored)

        if scored:
            current_score = sum(float(s.score) for s in scored) / len(scored)

    # 排名
    rankings = []
    if session:
        try:
            # 获取当前 schedule 的所有 team
            teams_for_ranking = db.query(DefenseTeam).filter(
                DefenseTeam.schedule_id == schedule_id
            ).order_by(DefenseTeam.team_number).all()

            # 获取这些 team 的 id 列表
            team_ids = [t.id for t in teams_for_ranking]

            # 只查询属于当前 session 且属于当前 schedule 的 teams 的 scores
            scores_query = db.query(DefenseJuryScore).filter(
                DefenseJuryScore.session_id == session.id,
                DefenseJuryScore.team_id.in_(team_ids) if team_ids else False
            ).all()

            # 按 team_id 分组
            scores_by_team = {}
            for s in scores_query:
                if s.team_id not in scores_by_team:
                    scores_by_team[s.team_id] = []
                scores_by_team[s.team_id].append(s)

            # 构建 team_scores
            team_scores = []
            for team in teams_for_ranking:
                if session.stage in ["PRESENTING", "DEFENSE"] and team.status in ["PENDING", "PRESENTING", "DEFENSE"]:
                    db.query(DefenseJuryScore).filter(
                        DefenseJuryScore.session_id == session.id,
                        DefenseJuryScore.team_id == team.id
                    ).delete(synchronize_session=False)
                    db.commit()
                    scores = []
                else:
                    scores = scores_by_team.get(team.id, [])
                score_list = [float(s.score) if s.score is not None else None for s in scores]
                valid_scores = [s for s in scores if s.score is not None]
                avg_score = sum(float(s.score) for s in valid_scores) / len(valid_scores) if valid_scores else None

                team_scores.append({
                    "team_id": team.id,
                    "team_number": team.team_number,
                    "work_title": team.work_title,
                    "scores": score_list,
                    "avg_score": avg_score
                })

            team_scores.sort(key=lambda x: x["avg_score"] or 0, reverse=True)

            for i, t in enumerate(team_scores):
                rankings.append({
                    "team_id": t["team_id"],
                    "team_number": t["team_number"],
                    "work_title": t["work_title"],
                    "scores": t["scores"],
                    "avg_score": t["avg_score"],
                    "rank": i + 1,
                    "is_current": t["team_id"] == current_team.id if current_team else False
                })
        except Exception as e:
            print(f"Error calculating rankings: {e}")
            rankings = []

    return {
        "schedule": {
            "id": schedule.id,
            "title": schedule.title,
            "class_id": schedule.class_id,
            "defense_date": schedule.defense_date.isoformat() if schedule.defense_date else None,
            "host_user_id": schedule.host_user_id,
            "presenting_time": schedule.presenting_time or 600,
            "scoring_time": schedule.scoring_time or 60,
            "defense_time": schedule.defense_time or 300,
            "needs_defense": schedule.needs_defense or False,
            "needs_roadshow": schedule.needs_roadshow or True,
            "score_dimensions": json.loads(schedule.score_dimensions) if schedule.score_dimensions else None
        },
        "session": {
            "id": session.id if session else None,
            "stage": session.stage if session else None,
            "current_team_index": session.current_team_index if session else 0,
            "presenting_end_time": session.presenting_end_time.isoformat() if session and session.presenting_end_time else None,
            "scoring_end_time": session.scoring_end_time.isoformat() if session and session.scoring_end_time else None
        } if session else None,
        "current_team": {
            "id": current_team.id,
            "team_id": current_team.id,
            "team_number": current_team.team_number,
            "work_title": current_team.work_title,
            "members": json.loads(current_team.members) if current_team.members and current_team.members.strip() else [],
            "ppt_url": get_accessible_url(current_team.ppt_url) if current_team.ppt_url else "",
            "pdf_url": get_accessible_url(current_team.pdf_url) if current_team.pdf_url else ""
        } if current_team else None,
        "progress": progress,
        "timer": timer,
        "scoring_progress": scoring_progress,
        "current_score": current_score,
        "rankings": rankings
    }


# ==================== PDF转图片 ====================
@router.get("/teams/{team_id}/pdf/images")
def get_pdf_images(
    team_id: int,
    db: Session = Depends(get_db)
):
    """获取PDF的页面图片列表"""
    team = db.query(DefenseTeam).filter(DefenseTeam.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="队伍不存在")

    pdf_url = team.pdf_url
    if not pdf_url:
        raise HTTPException(status_code=404, detail="PDF不存在")

    # 获取完整文件路径
    if pdf_url.startswith('/'):
        # 本地文件
        from pathlib import Path
        BASE_DIR = Path(__file__).resolve().parents[3]  # 项目根目录
        file_path = BASE_DIR / "backend" / pdf_url.lstrip('/')
    else:
        # 远程COS文件，需要先下载
        import tempfile
        import urllib.request
        import os

        temp_dir = Path(tempfile.mkdtemp())
        file_path = temp_dir / f"team_{team_id}_pdf.pdf"
        urllib.request.urlretrieve(pdf_url, file_path)

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="PDF文件不存在")

    # 转换为图片
    try:
        import fitz  # pymupdf
        doc = fitz.open(file_path)
        images = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            # 设置较高分辨率
            mat = fitz.Matrix(1.5, 1.5)  # 1.5倍缩放
            pix = page.get_pixmap(matrix=mat, alpha=False)

            # 保存为PNG
            img_dir = Path(__file__).resolve().parents[3] / "backend" / "uploads" / "defense_pdf_images" / f"team_{team_id}"
            img_dir.mkdir(parents=True, exist_ok=True)
            img_path = img_dir / f"page_{page_num + 1}.png"
            pix.save(str(img_path))

            # 返回相对URL
            img_url = f"/uploads/defense_pdf_images/team_{team_id}/page_{page_num + 1}.png"
            images.append({
                "page": page_num + 1,
                "url": img_url,
                "width": pix.width,
                "height": pix.height
            })

        doc.close()

        # 清理临时文件
        if not pdf_url.startswith('/'):
            import shutil
            shutil.rmtree(temp_dir.parent, ignore_errors=True)

        return {
            "team_id": team_id,
            "total_pages": len(images),
            "images": images
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF转换失败: {str(e)}")
