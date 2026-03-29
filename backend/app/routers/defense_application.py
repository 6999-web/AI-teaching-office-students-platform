"""
答辩队伍申请API
支持学生自行申请加入答辩队伍（需老师审批）
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from pydantic import BaseModel
from typing import List, Optional, Any
from datetime import datetime
import json

from backend.app.models.models import (
    SysUser, DefenseSchedule, DefenseTeam, DefenseTeamApplication,
    EduTeam, EduTeamMember, EduClassStudent, EduClass, get_db
)
from backend.app.routers.auth import get_current_user
from backend.app.utils.cos_utils import CosUploader, get_accessible_url
from backend.app.services.notification_service import NotificationService

router = APIRouter(prefix="/api/v1/defense", tags=["答辩申请"])


# ==================== Pydantic Models ====================
class ApplicationCreate(BaseModel):
    work_title: str
    members: List[dict]  # [{"user_id": 1, "name": "张三", "student_id": "2021001"}, ...]
    leader_id: Optional[int] = None  # 组长ID


class ApplicationResponse(BaseModel):
    id: int
    schedule_id: int
    applicant_id: int
    applicant_name: Optional[str] = None
    work_title: str
    members: List[dict]
    status: str
    team_id: Optional[int] = None
    rejection_reason: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None


class ApplicationApprove(BaseModel):
    action: str  # APPROVED/REJECTED
    team_id: Optional[int] = None  # 审批通过时可选分配到的队伍ID
    rejection_reason: Optional[str] = None  # 驳回原因


class TeamResponseWithNew(BaseModel):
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
    leader_id: Optional[int] = None
    apply_status: str = "APPLYING"


# ==================== 学生提交申请 ====================
@router.post("/schedules/{schedule_id}/applications", response_model=ApplicationResponse)
def submit_application(
    schedule_id: int,
    data: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生提交答辩申请"""
    if current_user.role != "STUDENT":
        raise HTTPException(status_code=403, detail="只有学生可以提交申请")

    # 检查答辩安排是否存在
    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")

    # 检查是否已经开始或已结束
    if schedule.status not in ["DRAFT", "PUBLISHED"]:
        raise HTTPException(status_code=400, detail="该答辩安排不允许申请")

    # 检查学生是否已有该场次的申请
    existing = db.query(DefenseTeamApplication).filter(
        DefenseTeamApplication.schedule_id == schedule_id,
        DefenseTeamApplication.applicant_id == current_user.id,
        DefenseTeamApplication.status.in_(["PENDING", "APPROVED"])
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="您已提交过申请，请勿重复提交")

    # 创建申请
    application = DefenseTeamApplication(
        schedule_id=schedule_id,
        applicant_id=current_user.id,
        work_title=data.work_title,
        members=json.dumps(data.members, ensure_ascii=False),
        status="PENDING",
        leader_id=data.leader_id or current_user.id
    )
    db.add(application)
    db.commit()
    db.refresh(application)

    members_list = json.loads(application.members) if application.members and application.members.strip() else []
    return ApplicationResponse(
        id=application.id,
        schedule_id=application.schedule_id,
        applicant_id=application.applicant_id,
        applicant_name=current_user.real_name or current_user.username,
        work_title=application.work_title,
        members=members_list,
        status=application.status,
        team_id=application.team_id,
        rejection_reason=application.rejection_reason,
        created_at=application.created_at,
        updated_at=application.updated_at
    )


# ==================== 获取申请列表（教师/管理员） ====================
@router.get("/schedules/{schedule_id}/applications", response_model=List[ApplicationResponse])
def get_applications(
    schedule_id: int,
    status: Optional[str] = Query(None, description="筛选状态: PENDING/APPROVED/REJECTED"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取申请列表（教师/管理员）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    query = db.query(DefenseTeamApplication).filter(
        DefenseTeamApplication.schedule_id == schedule_id
    )
    if status:
        query = query.filter(DefenseTeamApplication.status == status)

    applications = query.order_by(DefenseTeamApplication.created_at.desc()).all()

    # 批量获取申请人信息
    applicant_ids = [a.applicant_id for a in applications]
    applicants = db.query(SysUser.id, SysUser.real_name, SysUser.username).filter(
        SysUser.id.in_(applicant_ids)
    ).all() if applicant_ids else []
    applicant_map = {a.id: a for a in applicants}

    result = []
    for a in applications:
        applicant = applicant_map.get(a.applicant_id)
        members_list = json.loads(a.members) if a.members else []
        result.append(ApplicationResponse(
            id=a.id,
            schedule_id=a.schedule_id,
            applicant_id=a.applicant_id,
            applicant_name=applicant.real_name if applicant else None,
            work_title=a.work_title,
            members=members_list,
            status=a.status,
            team_id=a.team_id,
            rejection_reason=a.rejection_reason,
            created_at=a.created_at,
            updated_at=a.updated_at
        ))

    return result


# ==================== 教师审批申请 ====================
@router.put("/applications/{application_id}", response_model=ApplicationResponse)
async def approve_application(
    application_id: int,
    data: ApplicationApprove,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """教师审批申请"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 数据隔离：查询申请时验证班级归属
    application = db.query(DefenseTeamApplication).join(
        DefenseSchedule, DefenseTeamApplication.schedule_id == DefenseSchedule.id
    ).join(EduClass, DefenseSchedule.class_id == EduClass.id).filter(
        DefenseTeamApplication.id == application_id,
        or_(EduClass.teacher_id == current_user.id, current_user.role == "ADMIN")
    ).first()

    if not application:
        raise HTTPException(status_code=404, detail="申请不存在或无权审批此申请")

    if application.status != "PENDING":
        raise HTTPException(status_code=400, detail="该申请已处理")

    # 驳回
    if data.action == "REJECTED":
        application.status = "REJECTED"
        application.rejection_reason = data.rejection_reason
        db.commit()
        db.refresh(application)
        # 发送驳回通知
        await NotificationService.notify_defense_application_rejected(db, application, data.rejection_reason)

    # 审批通过
    elif data.action == "APPROVED":
        application.status = "APPROVED"
        # 如果指定了队伍ID，关联到已有队伍
        if data.team_id:
            team = db.query(DefenseTeam).filter(DefenseTeam.id == data.team_id).first()
            if not team:
                raise HTTPException(status_code=404, detail="指定的队伍不存在")
            application.team_id = data.team_id
            # 更新队伍信息
            team.work_title = application.work_title
            team.members = application.members
            team.leader_id = application.leader_id
            team.apply_status = "APPROVED"
        else:
            # 创建新队伍
            schedule = db.query(DefenseSchedule).filter(
                DefenseSchedule.id == application.schedule_id
            ).first()
            if not schedule:
                raise HTTPException(status_code=404, detail="答辩安排不存在")

            # 获取最大组号
            max_team = db.query(DefenseTeam).filter(
                DefenseTeam.schedule_id == application.schedule_id
            ).order_by(DefenseTeam.team_number.desc()).first()
            new_team_number = (max_team.team_number + 1) if max_team else 1

            # 解析成员信息
            members_data = json.loads(application.members) if application.members else []

            team = DefenseTeam(
                schedule_id=application.schedule_id,
                team_number=new_team_number,
                work_title=application.work_title,
                members=application.members,
                display_order=new_team_number,
                status="PENDING",
                leader_id=application.leader_id,
                apply_status="APPROVED"
            )
            db.add(team)
            db.flush()
            application.team_id = team.id

        db.commit()
        db.refresh(application)

        # 发送通过通知
        await NotificationService.notify_defense_application_approved(db, application)

        # 通知所有成员被安排到答辩小组
        if application.team_id:
            members_data = json.loads(application.members) if application.members else []
            for m in members_data:
                if m.get('user_id'):
                    await NotificationService.notify_defense_group_assigned(
                        db, m['user_id'], application.team_id, application.work_title
                    )
    else:
        raise HTTPException(status_code=400, detail="无效的操作")

    applicant = db.query(SysUser).filter(SysUser.id == application.applicant_id).first()
    members_list = json.loads(application.members) if application.members and application.members.strip() else []
    return ApplicationResponse(
        id=application.id,
        schedule_id=application.schedule_id,
        applicant_id=application.applicant_id,
        applicant_name=applicant.real_name if applicant else None,
        work_title=application.work_title,
        members=members_list,
        status=application.status,
        team_id=application.team_id,
        rejection_reason=application.rejection_reason,
        created_at=application.created_at,
        updated_at=application.updated_at
    )


# ==================== 学生查看自己的申请 ====================
@router.get("/schedules/{schedule_id}/my-application", response_model=Optional[ApplicationResponse])
def get_my_application(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生查看自己的申请"""
    if current_user.role != "STUDENT":
        raise HTTPException(status_code=403, detail="只有学生可以查看自己的申请")

    application = db.query(DefenseTeamApplication).filter(
        DefenseTeamApplication.schedule_id == schedule_id,
        DefenseTeamApplication.applicant_id == current_user.id
    ).order_by(DefenseTeamApplication.created_at.desc()).first()

    if not application:
        return None

    applicant = db.query(SysUser).filter(SysUser.id == application.applicant_id).first()
    members_list = json.loads(application.members) if application.members and application.members.strip() else []
    return ApplicationResponse(
        id=application.id,
        schedule_id=application.schedule_id,
        applicant_id=application.applicant_id,
        applicant_name=applicant.real_name if applicant else None,
        work_title=application.work_title,
        members=members_list,
        status=application.status,
        team_id=application.team_id,
        rejection_reason=application.rejection_reason,
        created_at=application.created_at,
        updated_at=application.updated_at
    )


# ==================== 学生撤回申请 ====================
@router.delete("/applications/{application_id}")
def cancel_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生撤回申请"""
    if current_user.role != "STUDENT":
        raise HTTPException(status_code=403, detail="只有学生可以撤回申请")

    application = db.query(DefenseTeamApplication).filter(
        DefenseTeamApplication.id == application_id
    ).first()
    if not application:
        raise HTTPException(status_code=404, detail="申请不存在")

    if application.applicant_id != current_user.id:
        raise HTTPException(status_code=403, detail="只能撤回自己的申请")

    if application.status != "PENDING":
        raise HTTPException(status_code=400, detail="只能撤回待审批的申请")

    db.delete(application)
    db.commit()

    return {"status": "success", "message": "撤回成功"}


# ==================== 上传队伍PPT ====================
@router.post("/teams/{team_id}/ppt")
async def upload_team_ppt(
    team_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """上传队伍答辩材料PDF（队长或教师）"""
    if current_user.role not in ["STUDENT", "TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    team = db.query(DefenseTeam).filter(DefenseTeam.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="队伍不存在")

    # 学生只能上传自己队伍的PPT
    if current_user.role == "STUDENT":
        members_data = json.loads(team.members) if team.members else []
        is_member = any(m.get("user_id") == current_user.id for m in members_data)
        is_leader = team.leader_id == current_user.id
        if not is_member and not is_leader:
            raise HTTPException(status_code=403, detail="只能上传自己队伍的PPT")

    # 检查文件类型
    allowed_extensions = {'.pdf'}
    ext = file.filename.split('.')[-1].lower() if file.filename else ''
    if f'.{ext}' not in allowed_extensions:
        raise HTTPException(status_code=400, detail="只允许上传PDF文件(.pdf)")

    # 读取文件内容
    content = await file.read()
    if len(content) > 100 * 1024 * 1024:  # 100MB限制
        raise HTTPException(status_code=400, detail="文件大小不能超过100MB")

    # 上传到COS
    uploader = CosUploader()
    import io

    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    if uploader.enabled:
        # 生成存储路径
        pdf_key = f"defense_ppt/team_{team_id}/{team_id}_{timestamp}.pdf"
        file_obj = io.BytesIO(content)
        success, file_url, error = uploader.upload_fileobj(file_obj, pdf_key, len(content))
        if not success:
            raise HTTPException(status_code=500, detail=f"上传PDF失败: {error}")
        pdf_url = file_url
    else:
        # 本地存储
        from pathlib import Path
        import os
        base_dir = Path(__file__).resolve().parents[3]
        upload_dir = base_dir / "backend" / "uploads" / "defense_ppt" / f"team_{team_id}"
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_name = f"{team_id}_{timestamp}.pdf"
        file_path = upload_dir / file_name
        with open(file_path, "wb") as f:
            f.write(content)
        file_url = f"/uploads/defense_ppt/team_{team_id}/{file_name}"
        pdf_url = file_url

    # 更新队伍PPT URL和PDF URL
    team.ppt_url = file_url
    team.pdf_url = pdf_url
    team.ppt_submitted = True
    db.commit()

    return {"status": "success", "ppt_url": file_url, "pdf_url": pdf_url}


# ==================== 删除队伍PPT ====================
@router.delete("/teams/{team_id}/ppt")
async def delete_team_ppt(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除队伍PPT（队长或教师）"""
    if current_user.role not in ["STUDENT", "TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    team = db.query(DefenseTeam).filter(DefenseTeam.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="队伍不存在")

    # 学生只能删除自己队伍的PPT
    if current_user.role == "STUDENT":
        members_data = json.loads(team.members) if team.members else []
        is_member = any(m.get("user_id") == current_user.id for m in members_data)
        is_leader = team.leader_id == current_user.id
        if not is_member and not is_leader:
            raise HTTPException(status_code=403, detail="只能删除自己队伍的PPT")

    # 删除PPT和PDF
    if team.ppt_url:
        team.ppt_url = None
    if team.pdf_url:
        team.pdf_url = None
    team.ppt_submitted = False
    db.commit()

    return {"status": "success", "message": "PPT已删除"}


# ==================== 获取学生所在队伍（通过申请） ====================
@router.get("/schedules/{schedule_id}/my-team", response_model=Optional[TeamResponseWithNew])
def get_my_team(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取学生所在的答辩队伍（通过申请审批后）"""
    if current_user.role != "STUDENT":
        raise HTTPException(status_code=403, detail="只有学生可以查看")

    # 查找该学生通过的申请
    application = db.query(DefenseTeamApplication).filter(
        DefenseTeamApplication.schedule_id == schedule_id,
        DefenseTeamApplication.applicant_id == current_user.id,
        DefenseTeamApplication.status == "APPROVED",
        DefenseTeamApplication.team_id.isnot(None)
    ).first()

    if not application or not application.team_id:
        return None

    team = db.query(DefenseTeam).filter(DefenseTeam.id == application.team_id).first()
    if not team:
        return None

    try:
        members_list = json.loads(team.members) if team.members and team.members.strip() else []
    except (json.JSONDecodeError, TypeError):
        members_list = []
    return TeamResponseWithNew(
        id=team.id,
        schedule_id=team.schedule_id,
        team_number=team.team_number,
        work_title=team.work_title,
        members=members_list,
        display_order=team.display_order,
        status=team.status,
        final_score=float(team.final_score) if team.final_score else None,
        ppt_url=get_accessible_url(team.ppt_url) if team.ppt_url else None,
        pdf_url=get_accessible_url(team.pdf_url) if team.pdf_url else None,
        leader_id=team.leader_id,
        apply_status=team.apply_status or "APPROVED"
    )
