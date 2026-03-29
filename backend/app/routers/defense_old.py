from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, date, timedelta
import json
from backend.app.models.models import (
    SysUser, DefenseFlow, ResProjectWork, EduClass, EduTeam, EduTeamMember,
    DefenseSchedule, DefenseTeam, DefenseJury, DefenseSession, DefenseJuryScore,
    EduTeamMember, EduCourse, get_db
)
from backend.app.routers.auth import get_current_user
from backend.app import socket_service

router = APIRouter(prefix="/api/v1/defense", tags=["在线答辩"])


# ==================== Pydantic Models ====================
class DefenseProjectResponse(BaseModel):
    id: int
    project_title: str
    student_group: str
    stage: str
    final_score: Optional[float]
    teacher_comment: Optional[str]
    created_at: datetime


class DefenseScoreRequest(BaseModel):
    score: float = 0  # 现场答辩评分
    score_type: str = "JURY"  # JURY-教师评分, PEER-学生评分
    comment: Optional[str] = None


class DefenseSubmitRequest(BaseModel):
    project_id: Optional[int] = None  # 可选，不传则根据files_info自动处理
    files_info: Optional[str] = None
    schedule_id: Optional[int] = None


# ==================== API接口 ====================
@router.post("/projects/sync")
def sync_defense_projects(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """同步学生答辩记录与状态基线库"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # TODO: 实现从老答辩系统同步的逻辑
    return {
        "status": "success",
        "synced_count": 0,
        "message": "同步完成"
    }


@router.get("/{defense_id}/status")
def get_defense_status(
    defense_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取某个答辩项目的当前进度"""
    defense = db.query(DefenseFlow).filter(DefenseFlow.id == defense_id).first()
    if not defense:
        raise HTTPException(status_code=404, detail="答辩项目不存在")

    return {
        "id": defense.id,
        "stage": defense.stage,
        "final_score": float(defense.final_score) if defense.final_score else None,
        "teacher_comment": defense.teacher_comment
    }


@router.post("/materials/submit")
async def submit_defense_materials(
    request: Request,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """在平台提交答辩文档"""
    from backend.app.models.models import EduClassStudent

    submit_payload = {}
    try:
        submit_payload = await request.json()
        if not isinstance(submit_payload, dict):
            submit_payload = {}
    except Exception:
        try:
            form = await request.form()
            submit_payload = dict(form)
        except Exception:
            submit_payload = {}

    submit_data = DefenseSubmitRequest(
        project_id=submit_payload.get("project_id"),
        files_info=submit_payload.get("files_info"),
        schedule_id=submit_payload.get("schedule_id"),
    )

    # 处理files_info获取项目信息
    project = None
    files_info_data = {}
    if submit_data.files_info:
        try:
            files_info_data = json.loads(submit_data.files_info)
        except:
            pass
    schedule_id = submit_data.schedule_id or files_info_data.get("schedule_id")
    try:
        schedule_id = int(schedule_id) if schedule_id is not None and schedule_id != "" else None
    except Exception:
        schedule_id = None

    # 如果没有project_id，尝试根据files_info查找或创建项目
    if not submit_data.project_id and files_info_data:
        group_name = files_info_data.get('group', '')
        title = files_info_data.get('title', '')

        if group_name or title:
            # 查找当前用户的作品
            if (current_user.role or '').upper() == 'STUDENT':
                if title:
                    project = db.query(ResProjectWork).filter(
                        ResProjectWork.uploader_id == current_user.id,
                        ResProjectWork.title == title
                    ).order_by(ResProjectWork.id.desc()).first()
            else:
                # 教师：根据title查找
                if title:
                    project = db.query(ResProjectWork).filter(
                        ResProjectWork.title == title
                    ).first()

            # 如果仍没找到项目但有title，直接创建一个
            if not project and title:
                # 获取学生的班级
                student_class_id = None
                if current_user.role == 'STUDENT':
                    class_students = db.query(EduClassStudent).filter(
                        EduClassStudent.student_id == current_user.id
                    ).first()
                    if class_students:
                        student_class_id = class_students.class_id

                project = ResProjectWork(
                    title=title,
                    description=files_info_data.get('group', ''),
                    team_members=files_info_data.get('group', '') or None,
                    uploader_id=current_user.id,
                    upload_mode='STUDENT',
                    audit_status='PENDING',
                    class_id=student_class_id  # 设置班级ID
                )
                db.add(project)
                db.commit()  # 提交以获取项目ID
    elif submit_data.project_id:
        project = db.query(ResProjectWork).filter(ResProjectWork.id == submit_data.project_id).first()

    # 如果仍然没有project，检查是否已有开启的答辩现场
    if project and project.class_id:
        # 查找该班级是否有开启的现场
        if schedule_id:
            active_session = db.query(DefenseSession).filter(
                DefenseSession.schedule_id == schedule_id,
                DefenseSession.ended_at == None
            ).first()
        else:
            active_session = db.query(DefenseSession).join(
                DefenseSchedule, DefenseSession.schedule_id == DefenseSchedule.id
            ).filter(
                DefenseSchedule.class_id == project.class_id,
                DefenseSession.ended_at == None
            ).first()

        if active_session:
            raise HTTPException(
                status_code=403,
                detail="答辩已开始，无法提交材料。如有特殊情况，请联系教师。"
            )

    # 如果没有找到项目，报错
    if not project:
        raise HTTPException(status_code=404, detail="请提供组别和作品标题以创建答辩项目")

    project_id = submit_data.project_id or project.id

    if not schedule_id and project and project.class_id:
        schedule = db.query(DefenseSchedule).filter(
            DefenseSchedule.class_id == project.class_id,
            DefenseSchedule.status == "PUBLISHED"
        ).order_by(DefenseSchedule.defense_date.desc(), DefenseSchedule.id.desc()).first()
        if schedule:
            schedule_id = schedule.id

    old_stage = None
    # 创建或更新答辩记录
    defense_query = db.query(DefenseFlow).filter(DefenseFlow.project_id == project_id)
    if schedule_id:
        defense_query = defense_query.filter(DefenseFlow.schedule_id == schedule_id)
    defense = defense_query.order_by(DefenseFlow.id.desc()).first()
    if defense:
        old_stage = defense.stage
        defense.stage = "等待评审"
    else:
        defense = DefenseFlow(
            project_id=project_id,
            schedule_id=schedule_id,
            student_group_id=str(current_user.id),
            stage="等待评审"
        )
        db.add(defense)

    db.commit()

    # 实时推送 - 通知教师有新的答辩材料待评审
    if old_stage != "等待评审":
        await socket_service.broadcast_to_class(
            project.class_id,
            socket_service.socket_events.DEFENSE_UPDATE,
            socket_service.event_payloads.defense_update(
                project.id,
                "等待评审",
                str(current_user.id),
                project.class_id
            )
        )

    # TODO: 调用老答辩系统API

    return {"message": "答辩材料提交成功", "stage": "等待评审"}


@router.post("/{defense_id}/score")
async def submit_defense_score(
    defense_id: int,
    score_data: DefenseScoreRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """教师打分"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    defense = db.query(DefenseFlow).filter(DefenseFlow.id == defense_id).first()
    if not defense:
        raise HTTPException(status_code=404, detail="答辩项目不存在")

    project = db.query(ResProjectWork).filter(ResProjectWork.id == defense.project_id).first()

    # 使用现场评分作为总分
    total_score = score_data.score

    old_stage = defense.stage
    defense.final_score = total_score
    defense.teacher_comment = score_data.comment
    defense.stage = "打分完成"

    db.commit()

    # 实时推送 - 通知学生答辩打分已完成
    if old_stage != "打分完成" and project:
        student_group_ids = defense.student_group_id.split(",") if defense.student_group_id else []
        for student_id in student_group_ids:
            try:
                await socket_service.notify_user(
                    int(student_id),
                    socket_service.socket_events.DEFENSE_UPDATE,
                    socket_service.event_payloads.defense_update(
                        project.id,
                        "打分完成",
                        defense.student_group_id,
                        project.class_id
                    )
                )
            except:
                pass

    # TODO: 同步到老的答辩系统

    return {"message": "打分提交成功", "final_score": total_score}


@router.get("/projects", response_model=List[DefenseProjectResponse])
def get_defense_projects(
    class_id: Optional[int] = None,
    schedule_id: Optional[int] = None,
    stage: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取答辩项目列表 - 包括已提交和未提交的项目"""
    from backend.app.models.models import EduClassStudent, EduTeamMember
    
    project_query = db.query(ResProjectWork)
    
    if current_user.role == "STUDENT":
        # 学生：只看自己上传的作品或自己团队的作品
        # 获取学生加入的团队ID
        team_members = db.query(EduTeamMember).filter(
            EduTeamMember.student_id == current_user.id
        ).all()
        student_team_ids = [m.team_id for m in team_members]
        
        # 筛选：自己上传的 或 团队的作品
        if student_team_ids:
            project_query = project_query.filter(
                db.or_(
                    ResProjectWork.uploader_id == current_user.id,
                    ResProjectWork.team_id.in_(student_team_ids)
                )
            )
        else:
            # 没有团队，只看自己上传的
            project_query = project_query.filter(ResProjectWork.uploader_id == current_user.id)
        
        # 学生只能看自己班级或自己团队的作品
        if not class_id:
            # 获取学生所在班级
            class_students = db.query(EduClassStudent).filter(
                EduClassStudent.student_id == current_user.id
            ).all()
            student_class_ids = [cs.class_id for cs in class_students]
            
            # 获取学生团队对应的班级
            if student_team_ids:
                teams = db.query(EduTeam).filter(EduTeam.id.in_(student_team_ids)).all()
                team_class_ids = [t.class_id for t in teams if t.class_id]
                student_class_ids.extend(team_class_ids)
            
            if student_class_ids:
                project_query = project_query.filter(ResProjectWork.class_id.in_(student_class_ids))
            else:
                # 没有班级则返回空
                return []
        else:
            project_query = project_query.filter(ResProjectWork.class_id == class_id)
    elif class_id:
        # 教师指定了班级
        project_query = project_query.filter(ResProjectWork.class_id == class_id)
    
    projects = project_query.all()
    
    # 获取已存在的答辩流程（按答辩安排区分）
    defense_dict = {}
    defenses_query = db.query(DefenseFlow)
    if schedule_id:
        defenses_query = defenses_query.filter(DefenseFlow.schedule_id == schedule_id)
    defenses = defenses_query.all()
    for d in defenses:
        defense_dict[d.project_id] = d
    
    result = []
    for project in projects:
        defense = defense_dict.get(project.id)
        stage_value = defense.stage if defense else "未提交"
        
        # 如果指定了stage过滤
        if stage and stage != stage_value:
            continue
            
        result.append(DefenseProjectResponse(
            id=defense.id if defense else 0,
            project_title=project.title,
            student_group=project.team_members or project.description or "未知",
            stage=stage_value,
            final_score=float(defense.final_score) if defense and defense.final_score else None,
            teacher_comment=defense.teacher_comment if defense else None,
            created_at=project.created_at
        ))
    
    # 按创建时间倒序
    result.sort(key=lambda x: x.created_at, reverse=True)
    
    return result


# ==================== 答辩安排 API ====================

class DefenseScheduleCreate(BaseModel):
    class_id: int
    title: str
    defense_date: date
    start_time: str
    end_time: str
    location: str
    requirements: Optional[str] = ""
    material_deadline: datetime
    question_deadline: datetime
    question_count: int = 2


class DefenseScheduleResponse(BaseModel):
    id: int
    class_id: int
    title: str
    defense_date: date
    start_time: str
    end_time: str
    location: str
    requirements: Optional[str]
    material_deadline: datetime
    question_deadline: datetime
    question_count: int
    status: str
    created_at: datetime


class DefenseScheduleUpdate(BaseModel):
    title: Optional[str] = None
    defense_date: Optional[date] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    location: Optional[str] = None
    requirements: Optional[str] = None
    material_deadline: Optional[datetime] = None
    question_deadline: Optional[datetime] = None
    question_count: Optional[int] = None
    status: Optional[str] = None


@router.post("/schedules", response_model=DefenseScheduleResponse)
def create_schedule(
    data: DefenseScheduleCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """创建答辩安排（草稿）"""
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
        material_deadline=data.material_deadline,
        question_deadline=data.question_deadline,
        question_count=data.question_count,
        status="DRAFT"
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    
    return DefenseScheduleResponse(
        id=schedule.id,
        class_id=schedule.class_id,
        title=schedule.title,
        defense_date=schedule.defense_date,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        location=schedule.location,
        requirements=schedule.requirements,
        material_deadline=schedule.material_deadline,
        question_deadline=schedule.question_deadline,
        question_count=schedule.question_count,
        status=schedule.status,
        created_at=schedule.created_at
    )


@router.get("/schedules", response_model=List[DefenseScheduleResponse])
def get_schedules(
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取答辩安排列表"""
    query = db.query(DefenseSchedule)
    
    if class_id:
        query = query.filter(DefenseSchedule.class_id == class_id)
    if status:
        query = query.filter(DefenseSchedule.status == status)
    
    schedules = query.order_by(DefenseSchedule.defense_date.desc()).all()
    return [
        DefenseScheduleResponse(
            id=s.id,
            class_id=s.class_id,
            title=s.title,
            defense_date=s.defense_date,
            start_time=s.start_time,
            end_time=s.end_time,
            location=s.location,
            requirements=s.requirements,
            material_deadline=s.material_deadline,
            question_deadline=s.question_deadline,
            question_count=s.question_count,
            status=s.status,
            created_at=s.created_at
        ) for s in schedules
    ]


@router.put("/schedules/{schedule_id}", response_model=DefenseScheduleResponse)
def update_schedule(
    schedule_id: int,
    data: DefenseScheduleUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """更新答辩安排"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(schedule, key, value)
    
    db.commit()
    db.refresh(schedule)
    
    return DefenseScheduleResponse(
        id=schedule.id,
        class_id=schedule.class_id,
        title=schedule.title,
        defense_date=schedule.defense_date,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        location=schedule.location,
        requirements=schedule.requirements,
        material_deadline=schedule.material_deadline,
        question_deadline=schedule.question_deadline,
        question_count=schedule.question_count,
        status=schedule.status,
        created_at=schedule.created_at
    )


@router.post("/schedules/{schedule_id}/publish")
async def publish_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """发布答辩安排"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    
    schedule.status = "PUBLISHED"
    db.commit()
    
    # 实时推送通知学生
    await socket_service.broadcast_to_class(
        schedule.class_id,
        socket_service.socket_events.DEFENSE_UPDATE,
        {
            "event": "schedule_published",
            "data": {
                "schedule_id": schedule.id,
                "title": schedule.title,
                "defense_date": str(schedule.defense_date),
                "message": f"答辩安排已发布：{schedule.title}"
            }
        }
    )
    
    return {"message": "答辩安排已发布"}


# ==================== 提问管理 API ====================

class QuestionCreate(BaseModel):
    schedule_id: int
    team_id: int
    content: str
    target_team_id: int


class QuestionResponse(BaseModel):
    id: int
    schedule_id: int
    team_id: int
    content: str
    target_team_id: int
    status: str
    score: Optional[float]
    created_at: datetime


@router.post("/questions", response_model=QuestionResponse)
def create_question(
    data: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生提交提问问题"""
    question = DefenseQuestion(
        schedule_id=data.schedule_id,
        team_id=data.team_id,
        content=data.content,
        target_team_id=data.target_team_id,
        status="PENDING"
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    
    return QuestionResponse(
        id=question.id,
        schedule_id=question.schedule_id,
        team_id=question.team_id,
        content=question.content,
        target_team_id=question.target_team_id,
        status=question.status,
        score=float(question.score) if question.score else None,
        created_at=question.created_at
    )


@router.get("/schedules/{schedule_id}/questions", response_model=List[QuestionResponse])
def get_schedule_questions(
    schedule_id: int,
    team_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取答辩提问列表"""
    query = db.query(DefenseQuestion).filter(DefenseQuestion.schedule_id == schedule_id)
    
    if team_id:
        query = query.filter(DefenseQuestion.team_id == team_id)
    
    questions = query.order_by(DefenseQuestion.created_at.desc()).all()
    
    return [
        QuestionResponse(
            id=q.id,
            schedule_id=q.schedule_id,
            team_id=q.team_id,
            content=q.content,
            target_team_id=q.target_team_id,
            status=q.status,
            score=float(q.score) if q.score else None,
            created_at=q.created_at
        ) for q in questions
    ]


@router.put("/questions/{question_id}/score")
def score_question(
    question_id: int,
    score: float,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """教师对提问评分（提问质量分）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    question = db.query(DefenseQuestion).filter(DefenseQuestion.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="提问不存在")
    
    question.score = score
    db.commit()
    
    return {"message": "提问评分成功", "score": score}


# ==================== 团队互评 API ====================

class PeerReviewCreate(BaseModel):
    schedule_id: int
    reviewer_team_id: int
    target_team_id: int
    score: float


class PeerReviewResponse(BaseModel):
    id: int
    schedule_id: int
    reviewer_team_id: int
    target_team_id: int
    score: float
    created_at: datetime


@router.post("/peer-reviews", response_model=PeerReviewResponse)
def create_peer_review(
    data: PeerReviewCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """团队互评"""
    # 检查是否已评分
    existing = db.query(DefensePeerReview).filter(
        DefensePeerReview.schedule_id == data.schedule_id,
        DefensePeerReview.reviewer_team_id == data.reviewer_team_id,
        DefensePeerReview.target_team_id == data.target_team_id
    ).first()
    
    if existing:
        existing.score = data.score
        db.commit()
        db.refresh(existing)
        return PeerReviewResponse(
            id=existing.id,
            schedule_id=existing.schedule_id,
            reviewer_team_id=existing.reviewer_team_id,
            target_team_id=existing.target_team_id,
            score=float(existing.score),
            created_at=existing.created_at
        )
    
    review = DefensePeerReview(
        schedule_id=data.schedule_id,
        reviewer_team_id=data.reviewer_team_id,
        target_team_id=data.target_team_id,
        score=data.score
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    
    return PeerReviewResponse(
        id=review.id,
        schedule_id=review.schedule_id,
        reviewer_team_id=review.reviewer_team_id,
        target_team_id=review.target_team_id,
        score=float(review.score),
        created_at=review.created_at
    )


@router.get("/schedules/{schedule_id}/peer-reviews", response_model=List[PeerReviewResponse])
def get_peer_reviews(
    schedule_id: int,
    team_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取团队互评列表"""
    query = db.query(DefensePeerReview).filter(DefensePeerReview.schedule_id == schedule_id)
    
    if team_id:
        query = query.filter(
            (DefensePeerReview.reviewer_team_id == team_id) |
            (DefensePeerReview.target_team_id == team_id)
        )
    
    reviews = query.all()
    
    return [
        PeerReviewResponse(
            id=r.id,
            schedule_id=r.schedule_id,
            reviewer_team_id=r.reviewer_team_id,
            target_team_id=r.target_team_id,
            score=float(r.score),
            created_at=r.created_at
        ) for r in reviews
    ]


@router.get("/schedules/{schedule_id}/peer-summary")
def get_peer_summary(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取团队互评汇总（去掉最高最低分）"""
    reviews = db.query(DefensePeerReview).filter(
        DefensePeerReview.schedule_id == schedule_id
    ).all()
    
    # 按被评团队分组
    team_scores = {}
    for r in reviews:
        if r.target_team_id not in team_scores:
            team_scores[r.target_team_id] = []
        team_scores[r.target_team_id].append(float(r.score))
    
    result = []
    for team_id, scores in team_scores.items():
        if len(scores) > 2:
            scores_sorted = sorted(scores)
            scores_sorted = scores_sorted[1:-1]  # 去掉最高最低
            avg = sum(scores_sorted) / len(scores_sorted)
        else:
            avg = sum(scores) / len(scores) if scores else 0
        
        result.append({
            "team_id": team_id,
            "average_score": round(avg, 2),
            "review_count": len(scores)
        })
    
    return result


# ==================== 评分配置 API ====================

class ScoreConfigRequest(BaseModel):
    weight_teacher: float = 0.50
    weight_peer: float = 0.30
    weight_question: float = 0.20


@router.post("/schedules/{schedule_id}/score-config")
def set_score_config(
    schedule_id: int,
    config: ScoreConfigRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """设置答辩评分配置"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    # 检查是否已存在
    existing = db.query(DefenseScoreConfig).filter(
        DefenseScoreConfig.schedule_id == schedule_id
    ).first()
    
    if existing:
        existing.weight_teacher = config.weight_teacher
        existing.weight_peer = config.weight_peer
        existing.weight_question = config.weight_question
        db.commit()
    else:
        score_config = DefenseScoreConfig(
            schedule_id=schedule_id,
            weight_teacher=config.weight_teacher,
            weight_peer=config.weight_peer,
            weight_question=config.weight_question
        )
        db.add(score_config)
        db.commit()
    
    return {"message": "评分配置已保存"}


@router.get("/schedules/{schedule_id}/score-config")
def get_score_config(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取答辩评分配置"""
    config = db.query(DefenseScoreConfig).filter(
        DefenseScoreConfig.schedule_id == schedule_id
    ).first()
    
    if not config:
        return {
            "weight_teacher": 0.50,
            "weight_peer": 0.30,
            "weight_question": 0.20
        }
    
    return {
        "weight_teacher": float(config.weight_teacher),
        "weight_peer": float(config.weight_peer),
        "weight_question": float(config.weight_question)
    }


@router.get("/schedules/{schedule_id}/final-scores")
def get_final_scores(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取最终成绩（汇总各项得分）"""
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    
    # 获取评分配置
    config = db.query(DefenseScoreConfig).filter(
        DefenseScoreConfig.schedule_id == schedule_id
    ).first()
    
    w_teacher = float(config.weight_teacher) if config else 0.50
    w_peer = float(config.weight_peer) if config else 0.30
    w_question = float(config.weight_question) if config else 0.20
    
    # 获取所有队伍
    teams = db.query(EduTeam).filter(EduTeam.class_id == schedule.class_id).all()
    session_ids = [sid for (sid,) in db.query(DefenseSession.id).filter(DefenseSession.schedule_id == schedule_id).all()]
    
    result = []
    for team in teams:
        # 教师/评委评分（优先从DefenseJuryScore获取平均分，没有则从DefenseFlow获取）
        if session_ids:
            jury_scores = db.query(DefenseJuryScore).filter(
                DefenseJuryScore.team_id == team.id,
                DefenseJuryScore.session_id.in_(session_ids)
            ).all()
        else:
            jury_scores = []
        if jury_scores:
            teacher_score = sum(float(s.total_score) for s in jury_scores) / len(jury_scores)
        else:
            defense = db.query(DefenseFlow).join(ResProjectWork).filter(
                ResProjectWork.team_id == team.id,
                DefenseFlow.schedule_id == schedule_id
            ).order_by(DefenseFlow.id.desc()).first()
            teacher_score = float(defense.final_score) if defense and defense.final_score else 0
        
        # 团队互评
        peer_reviews = db.query(DefensePeerReview).filter(
            DefensePeerReview.schedule_id == schedule_id,
            DefensePeerReview.target_team_id == team.id
        ).all()
        peer_scores = [float(r.score) for r in peer_reviews]
        if len(peer_scores) > 2:
            peer_scores = sorted(peer_scores)[1:-1]
        peer_score = sum(peer_scores) / len(peer_scores) if peer_scores else 0
        
        # 提问质量分
        questions = db.query(DefenseQuestion).filter(
            DefenseQuestion.schedule_id == schedule_id,
            DefenseQuestion.team_id == team.id
        ).all()
        question_scores = [float(q.score) if q.score else 0 for q in questions]
        question_score = sum(question_scores) / len(question_scores) if question_scores else 0
        
        # 计算总分
        total = teacher_score * w_teacher + peer_score * w_peer + question_score * w_question
        
        result.append({
            "team_id": team.id,
            "team_name": team.name,
            "teacher_score": round(teacher_score, 2),
            "peer_score": round(peer_score, 2),
            "question_score": round(question_score, 2),
            "total_score": round(total, 2),
            "weights": {
                "teacher": w_teacher,
                "peer": w_peer,
                "question": w_question
            },
            "jury_count": len(jury_scores) if jury_scores else 0,
            "peer_count": len(peer_scores)
        })
    
    return result


# ==================== 答辩现场实时管理 API ====================

class SessionCreate(BaseModel):
    schedule_id: int
    team_ids: List[int] = []


class SessionResponse(BaseModel):
    id: int
    schedule_id: int
    current_team_index: int
    stage: str
    grab_enabled: bool
    grab_count: int
    grab_limit: int
    grab_timeout: int
    grab_end_time: Optional[datetime] = None
    presenting_timeout: int = 600
    presenting_end_time: Optional[datetime] = None
    jury_timeout: int = 120
    jury_end_time: Optional[datetime] = None
    peer_timeout: int = 180
    peer_end_time: Optional[datetime] = None
    started_at: datetime
    ended_at: Optional[datetime]


class StageChangeRequest(BaseModel):
    stage: str
    team_index: Optional[int] = None
    grab_limit: Optional[int] = 3
    grab_timeout: Optional[int] = 60
    presenting_timeout: Optional[int] = 600


class TimerConfigRequest(BaseModel):
    grab_timeout: Optional[int] = None
    presenting_timeout: Optional[int] = None
    jury_timeout: Optional[int] = None
    peer_timeout: Optional[int] = None


class GrabRequest(BaseModel):
    team_id: int


class QuizUpdateRequest(BaseModel):
    question_content: str


class JuryScoreRequest(BaseModel):
    team_id: int
    score_items: dict
    comment: Optional[str] = ""


class PeerScoreRequest(BaseModel):
    target_team_id: int
    score: float


@router.post("/sessions", response_model=SessionResponse)
def create_session(
    data: SessionCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """创建答辩现场"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    session = DefenseSession(
        schedule_id=data.schedule_id,
        current_team_index=0,
        stage="PRESENTING",
        presenting_timeout=600,
        grab_timeout=60,
        jury_timeout=120,
        peer_timeout=180
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    
    return SessionResponse(
        id=session.id,
        schedule_id=session.schedule_id,
        current_team_index=session.current_team_index,
        stage=session.stage,
        grab_enabled=session.grab_enabled,
        grab_count=session.grab_count,
        grab_limit=session.grab_limit,
        grab_timeout=session.grab_timeout,
        grab_end_time=session.grab_end_time,
        presenting_timeout=session.presenting_timeout,
        presenting_end_time=session.presenting_end_time,
        jury_timeout=session.jury_timeout,
        jury_end_time=session.jury_end_time,
        peer_timeout=session.peer_timeout,
        peer_end_time=session.peer_end_time,
        started_at=session.started_at,
        ended_at=session.ended_at
    )


@router.get("/sessions/{session_id}", response_model=SessionResponse)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取答辩现场状态"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")
    
    return SessionResponse(
        id=session.id,
        schedule_id=session.schedule_id,
        current_team_index=session.current_team_index,
        stage=session.stage,
        grab_enabled=session.grab_enabled,
        grab_count=session.grab_count,
        grab_limit=session.grab_limit,
        grab_timeout=session.grab_timeout,
        grab_end_time=session.grab_end_time,
        presenting_timeout=session.presenting_timeout,
        presenting_end_time=session.presenting_end_time,
        jury_timeout=session.jury_timeout,
        jury_end_time=session.jury_end_time,
        peer_timeout=session.peer_timeout,
        peer_end_time=session.peer_end_time,
        started_at=session.started_at,
        ended_at=session.ended_at
    )


@router.get("/sessions/{session_id}/teams")
def get_session_teams(
    session_id: int,
    has_score: bool = Query(False, description="仅返回有成绩的队伍"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取现场所有队伍"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")
    
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == session.schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    
    teams = db.query(EduTeam).filter(EduTeam.class_id == schedule.class_id).order_by(EduTeam.id).all()

    # 获取有成绩的队伍ID列表
    scored_team_ids = set()
    if has_score:
        # 从DefenseFlow获取有最终成绩的队伍
        scored_defenses = db.query(DefenseFlow).filter(
            DefenseFlow.final_score != None,
            DefenseFlow.final_score > 0,
            DefenseFlow.schedule_id == session.schedule_id
        ).all()
        for d in scored_defenses:
            if d.project_id:
                project = db.query(ResProjectWork).filter(ResProjectWork.id == d.project_id).first()
                if project and project.team_id:
                    scored_team_ids.add(project.team_id)
        # 也从DefenseJuryScore获取
        jury_scores = db.query(DefenseJuryScore).filter(DefenseJuryScore.session_id == session.id).all()
        for j in jury_scores:
            if j.team_id:
                scored_team_ids.add(j.team_id)

    result = []
    original_index = 0
    for team in teams:
        # 如果需要过滤有成绩的队伍，跳过没有成绩的
        if has_score and team.id not in scored_team_ids:
            original_index += 1
            continue

        # 获取成员信息
        members = db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).all()
        member_names = []
        for m in members:
            user = db.query(SysUser).filter(SysUser.id == m.student_id).first()
            if user:
                member_names.append(user.real_name)
        
        result.append({
            "index": original_index,
            "team_id": team.id,
            "team_name": team.name,
            "members": "、".join(member_names) if member_names else "未知",
            "is_current": original_index == session.current_team_index,
            "is_finished": original_index < session.current_team_index
        })
        original_index += 1

    return result


@router.post("/sessions/{session_id}/stage")
async def change_stage(
    session_id: int,
    data: StageChangeRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """切换答辩阶段"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")
    
    old_stage = session.stage
    session.stage = data.stage
    
    if data.stage == "PRESENTING":
        if data.team_index is not None:
            session.current_team_index = data.team_index
        session.grab_enabled = False
    elif data.stage == "QA":
        session.grab_enabled = True
        session.grab_count = 0
        session.grab_limit = data.grab_limit or 3
        session.grab_timeout = data.grab_timeout or 60
        session.grab_end_time = datetime.now() + timedelta(seconds=session.grab_timeout)
    elif data.stage == "FINISHED":
        session.ended_at = datetime.now()
        session.grab_enabled = False
    
    db.commit()
    
    # 广播阶段变化
    await socket_service.broadcast_to_class(
        0,
        socket_service.socket_events.DEFENSE_UPDATE,
        {
            "event": "stage_changed",
            "data": {
                "session_id": session.id,
                "stage": session.stage,
                "team_index": session.current_team_index,
                "grab_enabled": session.grab_enabled
            }
        }
    )
    
    return {"message": "阶段切换成功", "stage": session.stage}

@router.post("/sessions/{session_id}/timer/config")
async def config_timer(
    session_id: int,
    data: TimerConfigRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")

    if data.grab_timeout is not None:
        session.grab_timeout = data.grab_timeout
    if data.presenting_timeout is not None:
        session.presenting_timeout = data.presenting_timeout
    if data.jury_timeout is not None:
        session.jury_timeout = data.jury_timeout
    if data.peer_timeout is not None:
        session.peer_timeout = data.peer_timeout

    db.commit()
    db.refresh(session)

    return {
        "message": "计时器配置已更新",
        "grab_timeout": session.grab_timeout,
        "jury_timeout": session.jury_timeout,
        "peer_timeout": session.peer_timeout,
    }


@router.post("/sessions/{session_id}/timer/start")
async def start_timer(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")

    end_time = None
    # 确保timeout有默认值
    presenting_t = session.presenting_timeout or 600
    grab_t = session.grab_timeout or 60
    jury_t = session.jury_timeout or 120
    peer_t = session.peer_timeout or 180

    if session.stage == "PRESENTING":
        session.presenting_end_time = datetime.now() + timedelta(seconds=presenting_t)
        end_time = session.presenting_end_time
    elif session.stage == "QA":
        session.grab_end_time = datetime.now() + timedelta(seconds=grab_t)
        end_time = session.grab_end_time
    elif session.stage == "JURY":
        session.jury_end_time = datetime.now() + timedelta(seconds=jury_t)
        end_time = session.jury_end_time
    elif session.stage == "PEER":
        session.peer_end_time = datetime.now() + timedelta(seconds=peer_t)
        end_time = session.peer_end_time
    else:
        raise HTTPException(status_code=400, detail=f"当前阶段不支持计时器: {session.stage}")

    db.commit()
    db.refresh(session)

    await socket_service.broadcast_to_class(
        0,
        socket_service.socket_events.DEFENSE_UPDATE,
        {
            "event": "timer_started",
            "data": {"session_id": session.id, "stage": session.stage, "end_time": end_time.isoformat() if end_time else None},
        },
    )

    return {"message": "计时器已启动", "stage": session.stage, "end_time": end_time.isoformat() if end_time else None}


@router.post("/sessions/{session_id}/timer/stop")
async def stop_timer(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")

    if session.stage == "PRESENTING":
        session.presenting_end_time = None
    elif session.stage == "QA":
        session.grab_end_time = None
    elif session.stage == "JURY":
        session.jury_end_time = None
    elif session.stage == "PEER":
        session.peer_end_time = None

    db.commit()

    await socket_service.broadcast_to_class(
        0,
        socket_service.socket_events.DEFENSE_UPDATE,
        {"event": "timer_stopped", "data": {"session_id": session.id, "stage": session.stage}},
    )

    return {"message": "计时器已停止", "stage": session.stage}

@router.post("/sessions/{session_id}/grab")
async def grab_question(
    session_id: int,
    data: GrabRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """抢答提问"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")
    
    if session.stage != "QA":
        raise HTTPException(status_code=400, detail="当前不是抢答阶段")
    
    if not session.grab_enabled:
        raise HTTPException(status_code=400, detail="抢答已结束")
    
    if session.grab_count >= session.grab_limit:
        raise HTTPException(status_code=400, detail="抢答名额已满")
    
    if datetime.now() > session.grab_end_time:
        raise HTTPException(status_code=400, detail="抢答时间已结束")
    
    # 检查是否已抢答
    existing = db.query(DefenseQuiz).filter(
        DefenseQuiz.session_id == session_id,
        DefenseQuiz.team_id == data.team_id,
        DefenseQuiz.status.in_(["GRABBED", "CONFIRMED"])
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="您已抢答")
    
    # 创建抢答记录
    quiz = DefenseQuiz(
        session_id=session_id,
        team_id=data.team_id,
        status="GRABBED"
    )
    db.add(quiz)
    session.grab_count += 1
    
    if session.grab_count >= session.grab_limit:
        session.grab_enabled = False
    
    db.commit()
    
    # 广播抢答成功
    team = db.query(EduTeam).filter(EduTeam.id == data.team_id).first()
    await socket_service.broadcast_to_class(
        0,
        socket_service.socket_events.DEFENSE_UPDATE,
        {
            "event": "grab_success",
            "data": {
                "quiz_id": quiz.id,
                "team_id": data.team_id,
                "team_name": team.name if team else "未知",
                "grab_count": session.grab_count,
                "grab_limit": session.grab_limit
            }
        }
    )
    
    return {"message": "抢答成功", "quiz_id": quiz.id, "need_question": True}


@router.put("/quizzes/{quiz_id}")
async def update_quiz(
    quiz_id: int,
    data: QuizUpdateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """补录问题内容"""
    quiz = db.query(DefenseQuiz).filter(DefenseQuiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="抢答记录不存在")
    
    quiz.question_content = data.question_content
    quiz.status = "CONFIRMED"
    db.commit()
    
    # 广播问题已确认
    team = db.query(EduTeam).filter(EduTeam.id == quiz.team_id).first()
    await socket_service.broadcast_to_class(
        0,
        socket_service.socket_events.DEFENSE_UPDATE,
        {
            "event": "question_confirmed",
            "data": {
                "quiz_id": quiz.id,
                "team_id": quiz.team_id,
                "team_name": team.name if team else "未知",
                "question": data.question_content
            }
        }
    )
    
    return {"message": "问题已确认"}


@router.get("/sessions/{session_id}/quizzes")
def get_session_quizzes(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取现场抢答列表"""
    quizzes = db.query(DefenseQuiz).filter(
        DefenseQuiz.session_id == session_id,
        DefenseQuiz.status.in_(["GRABBED", "CONFIRMED"])
    ).order_by(DefenseQuiz.grabbed_at).all()
    
    result = []
    for quiz in quizzes:
        team = db.query(EduTeam).filter(EduTeam.id == quiz.team_id).first()
        result.append({
            "id": quiz.id,
            "team_id": quiz.team_id,
            "team_name": team.name if team else "未知",
            "question_content": quiz.question_content,
            "status": quiz.status,
            "teacher_score": float(quiz.teacher_score) if quiz.teacher_score else None,
            "grabbed_at": quiz.grabbed_at.isoformat() if quiz.grabbed_at else None
        })
    
    return result


@router.post("/sessions/{session_id}/jury-score")
async def submit_jury_score(
    session_id: int,
    data: JuryScoreRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """评委评分"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")
    
    score_items = data.score_items
    total = (
        score_items.get("doc_score", 0) * 0.15 +
        score_items.get("system_score", 0) * 0.15 +
        score_items.get("teamwork_score", 0) * 0.10 +
        score_items.get("defense_performance", 0) * 0.25 +
        score_items.get("qa_performance", 0) * 0.20 +
        score_items.get("presentation_score", 0) * 0.15
    )
    total = round(total, 2)
    
    # 保存评分
    score = DefenseJuryScore(
        session_id=session_id,
        team_id=data.team_id,
        jury_id=current_user.id,
        score_items=json.dumps(data.score_items),
        total_score=total,
        comment=data.comment
    )
    db.add(score)
    
    # 记录实时分数
    live_score = DefenseLiveScore(
        session_id=session_id,
        team_id=data.team_id,
        score_type="JURY",
        reviewer_id=current_user.id,
        score=total
    )
    db.add(live_score)


    # 同步到 DefenseFlow.final_score（取所有评委的平均分）
    team = db.query(EduTeam).filter(EduTeam.id == data.team_id).first()
    if team:
        defense = db.query(DefenseFlow).join(ResProjectWork).filter(
            ResProjectWork.team_id == data.team_id,
            DefenseFlow.schedule_id == session.schedule_id
        ).order_by(DefenseFlow.id.desc()).first()
        if defense:
            # 计算该队伍的所有评委平均分
            all_jury_scores = db.query(DefenseJuryScore).filter(
                DefenseJuryScore.team_id == data.team_id,
                DefenseJuryScore.session_id == session_id
            ).all()
            if all_jury_scores:
                avg_score = sum(float(s.total_score) for s in all_jury_scores) / len(all_jury_scores)
                defense.final_score = avg_score
    db.commit()
    
    # 广播评分提交
    await socket_service.broadcast_to_class(
        0,
        socket_service.socket_events.DEFENSE_UPDATE,
        {
            "event": "jury_score_submitted",
            "data": {
                "team_id": data.team_id,
                "score": total
            }
        }
    )
    
    return {"message": "评分提交成功", "total_score": total}


@router.post("/sessions/{session_id}/peer-score")
async def submit_peer_score(
    session_id: int,
    data: PeerScoreRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生互评"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")
    
    # 获取当前用户的队伍
    team_member = db.query(EduTeamMember).filter(
        EduTeamMember.student_id == current_user.id
    ).first()
    
    if not team_member:
        raise HTTPException(status_code=400, detail="您不属于任何队伍")
    
    reviewer_team_id = team_member.team_id

    # 不能评价自己的队伍
    if reviewer_team_id == data.target_team_id:
        raise HTTPException(status_code=400, detail="不能评价自己的队伍")

    # 保存到 DefensePeerReview（统一存储）
    existing_peer = db.query(DefensePeerReview).filter(
        DefensePeerReview.schedule_id == session.schedule_id,
        DefensePeerReview.reviewer_team_id == reviewer_team_id,
        DefensePeerReview.target_team_id == data.target_team_id
    ).first()

    if existing_peer:
        existing_peer.score = data.score
    else:
        peer_review = DefensePeerReview(
            schedule_id=session.schedule_id,
            reviewer_team_id=reviewer_team_id,
            target_team_id=data.target_team_id,
            score=data.score
        )
        db.add(peer_review)

    # 同时记录到实时分数（用于现场展示）
    live_existing = db.query(DefenseLiveScore).filter(
        DefenseLiveScore.session_id == session_id,
        DefenseLiveScore.team_id == data.target_team_id,
        DefenseLiveScore.score_type == "PEER",
        DefenseLiveScore.reviewer_id == reviewer_team_id
    ).first()

    if live_existing:
        live_existing.score = data.score
    else:
        live_score = DefenseLiveScore(
            session_id=session_id,
            team_id=data.target_team_id,
            score_type="PEER",
            reviewer_id=reviewer_team_id,
            score=data.score
        )
        db.add(live_score)

    db.commit()

    # 广播互评提交
    await socket_service.broadcast_to_class(
        0,
        socket_service.socket_events.DEFENSE_UPDATE,
        {
            "event": "peer_score_submitted",
            "data": {
                "team_id": data.target_team_id,
                "reviewer_team_id": reviewer_team_id
            }
        }
    )
    
    return {"message": "互评提交成功"}


@router.get("/sessions/{session_id}/rankings")
def get_rankings(
    session_id: int,
    has_score: bool = Query(True, description="仅返回有分数的队伍"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取实时排名"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")
    
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == session.schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    
    # 获取评分配置
    config = db.query(DefenseScoreConfig).filter(
        DefenseScoreConfig.schedule_id == schedule.id
    ).first()
    
    w_jury = float(config.weight_teacher) if config else 0.70
    w_peer = float(config.weight_peer) if config else 0.30
    
    # 获取所有队伍
    teams = db.query(EduTeam).filter(EduTeam.class_id == schedule.class_id).order_by(EduTeam.id).all()
    
    rankings = []
    scored_count = 0
    for i, team in enumerate(teams):
        # 评委评分（取平均）
        jury_scores = db.query(DefenseJuryScore).filter(
            DefenseJuryScore.session_id == session_id,
            DefenseJuryScore.team_id == team.id
        ).all()
        jury_avg = sum([float(s.total_score) for s in jury_scores]) / len(jury_scores) if jury_scores else 0

        # 互评分数（取平均）
        peer_scores = db.query(DefenseLiveScore).filter(
            DefenseLiveScore.session_id == session_id,
            DefenseLiveScore.team_id == team.id,
            DefenseLiveScore.score_type == "PEER"
        ).all()
        peer_avg = sum([float(s.score) for s in peer_scores]) / len(peer_scores) if peer_scores else 0

        # 如果has_score=true，只返回有分数的队伍
        if has_score and jury_avg == 0 and peer_avg == 0:
            continue

        scored_count += 1
        jury_scores = db.query(DefenseJuryScore).filter(
            DefenseJuryScore.session_id == session_id,
            DefenseJuryScore.team_id == team.id
        ).all()
        jury_avg = sum([float(s.total_score) for s in jury_scores]) / len(jury_scores) if jury_scores else 0
        
        # 互评分数（取平均）
        peer_scores = db.query(DefenseLiveScore).filter(
            DefenseLiveScore.session_id == session_id,
            DefenseLiveScore.team_id == team.id,
            DefenseLiveScore.score_type == "PEER"
        ).all()
        peer_avg = sum([float(s.score) for s in peer_scores]) / len(peer_scores) if peer_scores else 0
        
        # 计算总分
        total = jury_avg * w_jury + peer_avg * w_peer
        
        rankings.append({
            "rank": i + 1,
            "team_id": team.id,
            "team_name": team.name,
            "jury_score": round(jury_avg, 2),
            "peer_score": round(peer_avg, 2),
            "total_score": round(total, 2),
            "is_current": i == session.current_team_index,
            "jury_count": len(jury_scores),
            "peer_count": len(peer_scores)
        })
    
    # 按总分排序
    rankings.sort(key=lambda x: x["total_score"], reverse=True)
    
    # 重新计算排名
    for i, r in enumerate(rankings):
        r["rank"] = i + 1
    
    return {
        "rankings": rankings,
        "weights": {"jury": w_jury, "peer": w_peer},
        "last_updated": datetime.now().isoformat()
    }


@router.get("/sessions/{session_id}/current-team")
def get_current_team(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取当前答辩队伍"""
    session = db.query(DefenseSession).filter(DefenseSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="答辩现场不存在")
    
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == session.schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    
    teams = db.query(EduTeam).filter(EduTeam.class_id == schedule.class_id).order_by(EduTeam.id).all()
    
    if session.current_team_index >= len(teams):
        return {"team": None, "progress": f"{len(teams)}/{len(teams)}"}
    
    team = teams[session.current_team_index]
    members = db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).all()
    member_names = []
    for m in members:
        user = db.query(SysUser).filter(SysUser.id == m.student_id).first()
        if user:
            member_names.append(user.real_name)
    
    return {
        "team": {
            "index": session.current_team_index,
            "team_id": team.id,
            "team_name": team.name,
            "members": "、".join(member_names) if member_names else "未知"
        },
        "progress": f"{session.current_team_index + 1}/{len(teams)}",
        "stage": session.stage,
        "grab_enabled": session.grab_enabled,
        "grab_limit": session.grab_limit,
        "grab_remaining": session.grab_limit - session.grab_count,
        "grab_timeout": session.grab_timeout
    }


@router.get("/sessions/by-schedule/{schedule_id}")
def get_session_by_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """通过schedule_id获取当前活跃的答辩现场"""
    session = db.query(DefenseSession).filter(
        DefenseSession.schedule_id == schedule_id
    ).order_by(DefenseSession.id.desc()).first()
    
    if not session:
        return None
    
    return SessionResponse(
        id=session.id,
        schedule_id=session.schedule_id,
        current_team_index=session.current_team_index,
        stage=session.stage,
        grab_enabled=session.grab_enabled,
        grab_count=session.grab_count,
        grab_limit=session.grab_limit,
        grab_timeout=session.grab_timeout,
        grab_end_time=session.grab_end_time,
        presenting_timeout=session.presenting_timeout,
        presenting_end_time=session.presenting_end_time,
        jury_timeout=session.jury_timeout,
        jury_end_time=session.jury_end_time,
        peer_timeout=session.peer_timeout,
        peer_end_time=session.peer_end_time,
        started_at=session.started_at,
        ended_at=session.ended_at
    )


# ==================== 公开大屏接口 ====================

@router.get("/screen/{schedule_id}")
def get_screen_data(
    schedule_id: int,
    db: Session = Depends(get_db)
):
    """公开大屏接口 - 无需登录"""
    
    # 获取答辩安排
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")
    
    # 获取关联的班级以获取课程ID
    edu_class = db.query(EduClass).filter(EduClass.id == schedule.class_id).first()
    course_id = edu_class.course_id if edu_class else None
    
    # 获取现场
    session = db.query(DefenseSession).filter(
        DefenseSession.schedule_id == schedule_id
    ).order_by(DefenseSession.id.desc()).first()
    
    # 获取该班级的队伍
    teams = db.query(EduTeam).filter(
        EduTeam.class_id == schedule.class_id
    ).order_by(EduTeam.id).all()
    
    team_list = []
    for i, team in enumerate(teams):
        members = db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).all()
        member_names = []
        for m in members:
            user = db.query(SysUser).filter(SysUser.id == m.student_id).first()
            if user:
                member_names.append(user.real_name)

        project = db.query(ResProjectWork).filter(ResProjectWork.team_id == team.id).first()
        project_title = project.project_title if project else team.name

        team_list.append({
            "index": i,
            "team_id": team.id,
            "team_name": project_title,
            "members": "、".join(member_names) if member_names else "未知"
        })
    
    # 如果有现场，获取排名数据
    rankings = []
    w_jury = 0.7
    w_peer = 0.3
    if session:
        # 获取评分配置
        config = db.query(DefenseScoreConfig).filter(
            DefenseScoreConfig.schedule_id == schedule_id
        ).first()
        w_jury = float(config.weight_teacher) if config else 0.70
        w_peer = float(config.weight_peer) if config else 0.30
        
        for i, team in enumerate(teams):
            # 查找该队伍的作品（通过team_id关联）
            project = db.query(ResProjectWork).filter(
                ResProjectWork.team_id == team.id
            ).first()
            defense = None
            if project:
                defense = db.query(DefenseFlow).filter(
                    DefenseFlow.project_id == project.id,
                    DefenseFlow.schedule_id == schedule_id
                ).order_by(DefenseFlow.id.desc()).first()
            defense_stage = defense.stage if defense and defense.stage else "未提交"
            has_submission = defense is not None and defense_stage != "未提交"
            scoring_completed = defense_stage == "打分完成"

            # 评委评分
            jury_scores = db.query(DefenseJuryScore).filter(
                DefenseJuryScore.session_id == session.id,
                DefenseJuryScore.team_id == team.id
            ).all()
            jury_avg = sum([float(s.total_score) for s in jury_scores]) / len(jury_scores) if jury_scores else 0
            
            # 互评分数
            peer_scores = db.query(DefenseLiveScore).filter(
                DefenseLiveScore.session_id == session.id,
                DefenseLiveScore.team_id == team.id,
                DefenseLiveScore.score_type == "PEER"
            ).all()
            peer_avg = sum([float(s.score) for s in peer_scores]) / len(peer_scores) if peer_scores else 0
            
            total = jury_avg * w_jury + peer_avg * w_peer
            
            rankings.append({
                "rank": i + 1,
                "team_id": team.id,
                "team_name": project.project_title if project else team.name,
                "jury_score": round(jury_avg, 2),
                "peer_score": round(peer_avg, 2),
                "total_score": round(total, 2),
                "is_current": session.current_team_index == i if session else False,
                "jury_count": len(jury_scores),
                "peer_count": len(peer_scores),
                "has_submission": has_submission,
                "scoring_completed": scoring_completed,
                "stage": defense_stage
            })
        
        # 按总分排序
        rankings.sort(key=lambda x: x["total_score"], reverse=True)
        for i, r in enumerate(rankings):
            r["rank"] = i + 1
    
    # 获取当前队伍信息
    current_team = None
    if session and session.current_team_index < len(team_list):
        current_team = team_list[session.current_team_index]

    quizzes = []
    if session:
        quiz_rows = db.query(DefenseQuiz).filter(
            DefenseQuiz.session_id == session.id,
            DefenseQuiz.status.in_(["GRABBED", "CONFIRMED"])
        ).order_by(DefenseQuiz.grabbed_at).all()
        for q in quiz_rows:
            team = db.query(EduTeam).filter(EduTeam.id == q.team_id).first()
            quizzes.append({
                "id": q.id,
                "team_id": q.team_id,
                "team_name": team.name if team else "未知",
                "question_content": q.question_content,
                "status": q.status,
                "teacher_score": float(q.teacher_score) if q.teacher_score else None,
                "grabbed_at": q.grabbed_at.isoformat() if q.grabbed_at else None
            })
    
    return {
        "schedule": {
            "id": schedule.id,
            "class_id": schedule.class_id,
            "course_id": course_id,
            "title": schedule.title,
            "defense_date": schedule.defense_date.isoformat() if schedule.defense_date else None,
            "location": schedule.location,
            "start_time": schedule.start_time,
            "end_time": schedule.end_time
        },
        "session": {
            "id": session.id if session else None,
            "stage": session.stage if session else None,
            "current_team_index": session.current_team_index if session else 0,
            "grab_enabled": session.grab_enabled if session else False,
            "grab_limit": session.grab_limit if session else 3,
            "grab_count": session.grab_count if session else 0,
            "grab_remaining": (session.grab_limit - session.grab_count) if session else 0,
            "grab_timeout": getattr(session, 'grab_timeout', 60) or 60,
            "grab_end_time": getattr(session, 'grab_end_time', None).isoformat() if getattr(session, 'grab_end_time', None) else None,
            "presenting_timeout": getattr(session, 'presenting_timeout', 600) or 600,
            "presenting_end_time": getattr(session, 'presenting_end_time', None).isoformat() if getattr(session, 'presenting_end_time', None) else None,
            "jury_timeout": getattr(session, 'jury_timeout', 120) or 120,
            "jury_end_time": getattr(session, 'jury_end_time', None).isoformat() if getattr(session, 'jury_end_time', None) else None,
            "peer_timeout": getattr(session, 'peer_timeout', 180) or 180,
            "peer_end_time": getattr(session, 'peer_end_time', None).isoformat() if getattr(session, 'peer_end_time', None) else None
        } if session else None,
        "current_team": current_team,
        "progress": f"{session.current_team_index + 1}/{len(teams)}" if session else f"0/{len(teams)}",
        "teams": team_list,
        "quizzes": quizzes,
        "rankings": rankings,
        "weights": {"jury": w_jury if session else 0.7, "peer": w_peer if session else 0.3}
    }


# ==================== 评分维度配置 API ====================

@router.get("/score-items/{course_id}")
def get_score_items(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取评分维度"""
    items = db.query(DefenseScoreItem).filter(
        DefenseScoreItem.course_id == course_id
    ).order_by(DefenseScoreItem.sort_order).all()
    
    if not items:
        # 返回默认维度
        return [
            {"id": 1, "name": "内容完整性", "weight": 25},
            {"id": 2, "name": "成果展示", "weight": 25},
            {"id": 3, "name": "表达展示", "weight": 20},
            {"id": 4, "name": "答辩表现", "weight": 30}
        ]
    
    return [{"id": i.id, "name": i.name, "weight": float(i.weight)} for i in items]


@router.post("/score-items/{course_id}")
def set_score_items(
    course_id: int,
    items: List[dict],
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """设置评分维度"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")
    
    # 删除旧的
    db.query(DefenseScoreItem).filter(DefenseScoreItem.course_id == course_id).delete()
    
    # 添加新的
    for i, item in enumerate(items):
        score_item = DefenseScoreItem(
            course_id=course_id,
            name=item["name"],
            weight=item["weight"],
            sort_order=i
        )
        db.add(score_item)
    
    db.commit()
    return {"message": "评分维度已保存"}
