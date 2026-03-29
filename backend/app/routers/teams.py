from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
import re
import io
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from backend.app.models.models import EduTeam, EduTeamMember, SysUser, EduClass, EduClassStudent, ResProjectWork, get_db
from backend.app.routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/teams", tags=["团队管理"])


# ==================== Pydantic Models ====================
class TeamCreate(BaseModel):
    class_id: int
    name: str
    description: Optional[str] = None
    leader_id: Optional[int] = None


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    leader_id: Optional[int] = None


class TeamMemberAdd(BaseModel):
    student_id: int
    role: str = "MEMBER"  # LEADER / MEMBER


class TeamResponse(BaseModel):
    id: int
    class_id: int
    class_name: Optional[str] = None
    teacher_id: int
    leader_id: Optional[int]
    leader_name: Optional[str] = None
    name: str
    description: Optional[str]
    member_count: int = 0
    created_by: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TeamMemberResponse(BaseModel):
    id: int
    team_id: int
    student_id: int
    student_name: Optional[str] = None
    student_username: Optional[str] = None
    role: str
    joined_at: datetime

    class Config:
        from_attributes = True


class TeamOverviewResponse(BaseModel):
    id: int
    class_id: int
    class_name: Optional[str] = None
    teacher_id: int
    leader_id: Optional[int]
    leader_name: Optional[str] = None
    name: str
    description: Optional[str]
    member_count: int = 0
    member_names: List[str] = []
    created_by: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class StudentOverviewResponse(BaseModel):
    student_id: int
    student_name: Optional[str] = None
    student_username: Optional[str] = None
    class_id: int
    class_name: Optional[str] = None
    team_id: Optional[int] = None
    team_name: Optional[str] = None
    team_role: Optional[str] = None


class SyncTeamsResponse(BaseModel):
    classes: int = 0
    scanned_works: int = 0
    created_teams: int = 0
    updated_works: int = 0
    created_members: int = 0
    updated_leaders: int = 0


def parse_class_id(value):
    if value is None:
        return None
    if isinstance(value, int):
        return value
    raw = str(value).strip().lower()
    if raw in ("", "null", "none", "undefined"):
        return None
    if raw.isdigit():
        return int(raw)
    return None


def split_member_tokens(value: Optional[str]) -> List[str]:
    raw = str(value or "").strip()
    if not raw:
        return []
    raw = raw.replace("（", "(").replace("）", ")")
    parts = re.split(r"[,\n，;；、/]+", raw)
    result = []
    for p in parts:
        s = str(p or "").strip()
        if not s:
            continue
        s = re.sub(r"\(.*?\)", "", s).strip()
        s = s.replace("\ufeff", "").replace("\u200b", "").replace("\xa0", " ")
        s = re.sub(r"\s+", "", s).strip()
        if s and s not in result:
            result.append(s)
    return result


def resolve_student_id(db: Session, token: str) -> Optional[int]:
    raw = str(token or "").strip()
    if not raw:
        return None
    compact = re.sub(r"\s+", "", raw.replace("\ufeff", "").replace("\u200b", "").replace("\xa0", " ")).strip()

    user = db.query(SysUser).filter(SysUser.username == raw).first()
    if user:
        return int(user.id)
    if compact and compact != raw:
        user = db.query(SysUser).filter(SysUser.username == compact).first()
        if user:
            return int(user.id)

    user = db.query(SysUser).filter(SysUser.real_name == raw).first()
    if user:
        return int(user.id)
    if compact and compact != raw:
        user = db.query(SysUser).filter(SysUser.real_name == compact).first()
        if user:
            return int(user.id)
    return None


def sync_teams_from_works_for_classes(db: Session, current_user: SysUser, classes: List[EduClass]) -> None:
    if not classes:
        return

    for cls in classes:
        teacher_id = cls.teacher_id or current_user.id
        allowed_ids = {
            int(cs.student_id)
            for cs in db.query(EduClassStudent).filter(EduClassStudent.class_id == cls.id).all()
            if cs.student_id
        }
        allowed_id_set = allowed_ids if allowed_ids else None

        works = (
            db.query(ResProjectWork)
            .filter(ResProjectWork.class_id == cls.id)
            .filter(ResProjectWork.team_members != None)
            .order_by(ResProjectWork.id.asc())
            .all()
        )

        for work in works:
            tokens = split_member_tokens(work.team_members)
            if not tokens:
                continue
            is_team_work = str(getattr(work, "work_type", "") or "").upper() == "TEAM"
            if (not is_team_work) and (not work.team_id) and len(tokens) < 2:
                continue

            leader_token = tokens[0]
            leader_id = resolve_student_id(db, leader_token)
            if allowed_id_set is not None and leader_id not in allowed_id_set:
                leader_id = None

            member_ids: List[int] = []
            for t in tokens:
                sid = resolve_student_id(db, t)
                if not sid:
                    continue
                if allowed_id_set is not None and sid not in allowed_id_set:
                    continue
                if sid not in member_ids:
                    member_ids.append(sid)

            if leader_id is None and member_ids:
                leader_id = member_ids[0]

            team = None
            if work.team_id:
                team = db.query(EduTeam).get(work.team_id)
                if team and team.class_id != cls.id:
                    team = None

            if not team:
                team_name = f"{leader_token}团队" if leader_token else f"团队_{cls.id}_{work.id}"
                team_name = team_name[:100]
                team = db.query(EduTeam).filter(EduTeam.class_id == cls.id, EduTeam.name == team_name).first()

            if not team:
                team_name = f"{leader_token}团队" if leader_token else f"团队_{cls.id}_{work.id}"
                team_name = team_name[:100]
                team = EduTeam(
                    class_id=cls.id,
                    teacher_id=teacher_id,
                    leader_id=leader_id,
                    name=team_name,
                    description=("自动同步：" + "、".join(tokens))[:500]
                )
                db.add(team)
                db.flush()
            else:
                if not team.teacher_id:
                    team.teacher_id = teacher_id
                if not team.leader_id and leader_id:
                    team.leader_id = leader_id

            existing = db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).all()
            existing_map = {int(m.student_id): m for m in existing if m.student_id}
            if member_ids:
                for sid in member_ids:
                    if sid in existing_map:
                        if sid == leader_id and existing_map[sid].role != "LEADER":
                            existing_map[sid].role = "LEADER"
                        continue
                    role = "LEADER" if sid == leader_id else "MEMBER"
                    db.add(EduTeamMember(team_id=team.id, student_id=sid, role=role))

            work.team_id = team.id
            if not is_team_work:
                work.work_type = "TEAM"

    db.commit()


# ==================== 团队管理接口 ====================
@router.post("", response_model=TeamResponse)
def create_team(
    team: TeamCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """创建团队"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="只有教师可以创建团队")

    # 验证班级存在且属于该教师
    edu_class = db.query(EduClass).filter(
        EduClass.id == team.class_id,
        EduClass.teacher_id == current_user.id
    ).first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在或无权限")

    # 如果指定了团队长，验证是班级学生
    if team.leader_id:
        member = db.query(EduClassStudent).filter(
            EduClassStudent.class_id == team.class_id,
            EduClassStudent.student_id == team.leader_id
        ).first()
        if not member:
            raise HTTPException(status_code=400, detail="团队长必须是班级学生")

    new_team = EduTeam(
        class_id=team.class_id,
        teacher_id=current_user.id,
        leader_id=team.leader_id,
        name=team.name,
        description=team.description
    )
    db.add(new_team)
    db.commit()
    db.refresh(new_team)

    # 如果指定了团队长，自动添加为成员
    if team.leader_id:
        member = EduTeamMember(
            team_id=new_team.id,
            student_id=team.leader_id,
            role="LEADER"
        )
        db.add(member)
        db.commit()

    return TeamResponse(
        id=new_team.id,
        class_id=new_team.class_id,
        class_name=edu_class.name,
        teacher_id=new_team.teacher_id,
        leader_id=new_team.leader_id,
        leader_name=db.query(SysUser).get(new_team.leader_id).real_name if new_team.leader_id else None,
        name=new_team.name,
        description=new_team.description,
        member_count=1 if new_team.leader_id else 0,
        created_at=new_team.created_at
    )


@router.get("", response_model=List[TeamResponse])
def get_teams(
    class_id: Optional[str] = Query(None, description="班级ID筛选"),
    team_type: Optional[str] = Query(None, description="团队类型: teacher-教师创建, student-学生创建, all-全部"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取团队列表"""
    # 学生只能看自己班级的团队
    if current_user.role == "STUDENT":
        class_students = db.query(EduClassStudent).filter(EduClassStudent.student_id == current_user.id).all()
        student_class_ids = [cs.class_id for cs in class_students]
        if not student_class_ids:
            return []
        query = db.query(EduTeam).filter(EduTeam.class_id.in_(student_class_ids))
    elif current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")
    else:
        query = db.query(EduTeam).filter(EduTeam.teacher_id == current_user.id)

    # 根据团队类型筛选
    if team_type == "teacher":
        query = query.filter(EduTeam.created_by == None)
    elif team_type == "student":
        query = query.filter(EduTeam.created_by != None)

    class_id_value = parse_class_id(class_id)
    if class_id_value:
        query = query.filter(EduTeam.class_id == class_id_value)

    teams = query.order_by(EduTeam.created_at.desc()).all()

    result = []
    for team in teams:
        edu_class = db.query(EduClass).get(team.class_id)
        member_count = db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).count()
        leader_name = None
        if team.leader_id:
            leader = db.query(SysUser).get(team.leader_id)
            leader_name = leader.real_name if leader else None

        result.append(TeamResponse(
            id=team.id,
            class_id=team.class_id,
            class_name=edu_class.name if edu_class else None,
            teacher_id=team.teacher_id,
            leader_id=team.leader_id,
            leader_name=leader_name,
            name=team.name,
            description=team.description,
            member_count=member_count,
            created_at=team.created_at
        ))

    return result


@router.get("/overview", response_model=List[TeamOverviewResponse])
def get_team_overview(
    class_id: Optional[str] = Query(None, description="班级ID筛选"),
    team_type: Optional[str] = Query(None, description="团队类型: teacher-教师创建, student-学生创建, all-全部"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取团队概览（含成员列表）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    class_id_value = parse_class_id(class_id)
    class_query = db.query(EduClass)
    if current_user.role != "ADMIN":
        class_query = class_query.filter(EduClass.teacher_id == current_user.id)
    if class_id_value:
        class_query = class_query.filter(EduClass.id == class_id_value)
    classes = class_query.all()
    sync_teams_from_works_for_classes(db, current_user, classes)

    query = db.query(EduTeam)
    if current_user.role != "ADMIN":
        query = query.filter(EduTeam.teacher_id == current_user.id)

    # 根据团队类型筛选
    if team_type == "teacher":
        query = query.filter(EduTeam.created_by == None)  # 教师创建的团队
    elif team_type == "student":
        query = query.filter(EduTeam.created_by != None)  # 学生创建的团队
        query = query.filter(EduTeam.teacher_id == current_user.id)
    if class_id_value:
        query = query.filter(EduTeam.class_id == class_id_value)
    teams = query.order_by(EduTeam.created_at.desc()).all()
    team_ids = [t.id for t in teams]

    works = []
    if team_ids:
        members = db.query(EduTeamMember).filter(EduTeamMember.team_id.in_(team_ids)).all()
        student_ids = [m.student_id for m in members]
        students = db.query(SysUser).filter(SysUser.id.in_(student_ids)).all() if student_ids else []
        student_map = {s.id: s for s in students}

        best_roles_by_team = {tid: {} for tid in team_ids}  # team_id -> {student_id: "LEADER"/"MEMBER"}
        joined_at_by_team = {tid: {} for tid in team_ids}  # team_id -> {student_id: datetime}
        for m in members:
            if not m.team_id or not m.student_id:
                continue
            tid = int(m.team_id)
            sid = int(m.student_id)
            if tid not in best_roles_by_team:
                continue
            prev_role = best_roles_by_team[tid].get(sid)
            role = (m.role or "MEMBER").upper()
            if prev_role is None or (prev_role != "LEADER" and role == "LEADER"):
                best_roles_by_team[tid][sid] = "LEADER" if role == "LEADER" else "MEMBER"
            prev_joined = joined_at_by_team[tid].get(sid)
            if prev_joined is None or (m.joined_at and m.joined_at < prev_joined):
                joined_at_by_team[tid][sid] = m.joined_at or datetime.min

        member_map = {tid: [] for tid in team_ids}
        for tid in team_ids:
            items = []
            for sid, role in best_roles_by_team.get(tid, {}).items():
                student = student_map.get(sid)
                label = (student.real_name or student.username) if student else ""
                if role == "LEADER":
                    label = f"{label}(队长)" if label else "队长"
                if label:
                    items.append((0 if role == "LEADER" else 1, joined_at_by_team[tid].get(sid) or datetime.min, label))
            items.sort(key=lambda x: (x[0], x[1]))
            member_map[tid] = [x[2] for x in items]

        works = (
            db.query(ResProjectWork)
            .filter(ResProjectWork.team_id.in_(team_ids))
            .filter(ResProjectWork.team_members != None)
            .order_by(ResProjectWork.id.desc())
            .all()
        )
    else:
        member_map = {}

    team_members_text = {}
    for w in works:
        if w.team_id and w.team_id not in team_members_text:
            team_members_text[w.team_id] = w.team_members

    result = []
    for team in teams:
        edu_class = db.query(EduClass).get(team.class_id)
        leader_name = None
        if team.leader_id:
            leader = db.query(SysUser).get(team.leader_id)
            leader_name = (leader.real_name or leader.username) if leader else None

        member_names = member_map.get(team.id, []) if team_ids else []
        if not member_names:
            tokens = split_member_tokens(team_members_text.get(team.id))
            if tokens:
                member_names = tokens
                if not leader_name:
                    leader_name = tokens[0]
        result.append(TeamOverviewResponse(
            id=team.id,
            class_id=team.class_id,
            class_name=edu_class.name if edu_class else None,
            teacher_id=team.teacher_id,
            leader_id=team.leader_id,
            leader_name=leader_name,
            name=team.name,
            description=team.description,
            member_count=len(member_names),
            member_names=member_names,
            created_at=team.created_at
        ))

    return result


@router.post("/sync-from-works", response_model=SyncTeamsResponse)
def sync_teams_from_works(
    class_id: Optional[str] = Query(None, description="班级ID筛选"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """从作品数据同步团队（团队长=成员列表第一个，成员=列表所有人）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    class_id_value = parse_class_id(class_id)
    class_query = db.query(EduClass)
    if current_user.role != "ADMIN":
        class_query = class_query.filter(EduClass.teacher_id == current_user.id)
    if class_id_value:
        class_query = class_query.filter(EduClass.id == class_id_value)
    classes = class_query.all()
    if not classes:
        return SyncTeamsResponse(classes=0)

    resp = SyncTeamsResponse(classes=len(classes))
    for cls in classes:
        teacher_id = cls.teacher_id or current_user.id
        allowed_ids = {
            int(cs.student_id)
            for cs in db.query(EduClassStudent).filter(EduClassStudent.class_id == cls.id).all()
            if cs.student_id
        }

        works = (
            db.query(ResProjectWork)
            .filter(ResProjectWork.class_id == cls.id)
            .filter(ResProjectWork.team_id == None)
            .filter(ResProjectWork.team_members != None)
            .order_by(ResProjectWork.id.asc())
            .all()
        )
        for work in works:
            resp.scanned_works += 1
            tokens = split_member_tokens(work.team_members)
            if not tokens:
                continue
            if len(tokens) < 2 and str(getattr(work, "work_type", "") or "").upper() != "TEAM":
                continue

            leader_token = tokens[0]
            leader_id = resolve_student_id(db, leader_token)
            if leader_id not in allowed_ids:
                leader_id = None

            member_ids: List[int] = []
            for t in tokens:
                sid = resolve_student_id(db, t)
                if not sid or sid not in allowed_ids:
                    continue
                if sid not in member_ids:
                    member_ids.append(sid)

            if not member_ids:
                continue

            if leader_id is None:
                leader_id = member_ids[0]

            team_name = f"{leader_token}团队" if leader_token else f"团队_{cls.id}_{work.id}"
            team_name = team_name[:100]

            team = db.query(EduTeam).filter(EduTeam.class_id == cls.id, EduTeam.name == team_name).first()
            if not team:
                team = EduTeam(
                    class_id=cls.id,
                    teacher_id=teacher_id,
                    leader_id=leader_id,
                    name=team_name,
                    description=("自动同步：" + "、".join(tokens))[:500]
                )
                db.add(team)
                db.flush()
                resp.created_teams += 1
            else:
                if not team.leader_id and leader_id:
                    team.leader_id = leader_id
                    resp.updated_leaders += 1

            existing = db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).all()
            existing_map = {int(m.student_id): m for m in existing if m.student_id}
            for sid in member_ids:
                if sid in existing_map:
                    if sid == leader_id and existing_map[sid].role != "LEADER":
                        existing_map[sid].role = "LEADER"
                    continue
                role = "LEADER" if sid == leader_id else "MEMBER"
                db.add(EduTeamMember(team_id=team.id, student_id=sid, role=role))
                resp.created_members += 1

            work.team_id = team.id
            if str(getattr(work, "work_type", "") or "").upper() != "TEAM":
                work.work_type = "TEAM"
            resp.updated_works += 1

        db.commit()

    return resp


@router.post("/import")
async def import_teams(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """批量导入团队（Excel/CSV）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    content = await file.read()
    teams_to_import = []

    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(content))
        ws = wb.active

        headers = []
        for cell in ws[1]:
            headers.append(cell.value)

        name_idx = None
        class_name_idx = None
        member1_name_idx = None
        member1_id_idx = None
        member2_name_idx = None
        member2_id_idx = None
        leader_name_idx = None
        leader_id_idx = None

        for i, h in enumerate(headers):
            h_str = str(h).strip() if h else ""
            if "团队名称" in h_str:
                name_idx = i
            elif "班级名称" in h_str:
                class_name_idx = i
            elif "成员1姓名" in h_str:
                member1_name_idx = i
            elif "成员1学号" in h_str:
                member1_id_idx = i
            elif "成员2姓名" in h_str:
                member2_name_idx = i
            elif "成员2学号" in h_str:
                member2_id_idx = i
            elif "团队长姓名" in h_str:
                leader_name_idx = i
            elif "团队长学号" in h_str:
                leader_id_idx = i

        if name_idx is None or class_name_idx is None:
            return {"success": False, "message": "Excel格式不正确，需要包含'团队名称'和'班级名称'列"}

        for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
            team_name = row[name_idx].value if name_idx < len(row) else None
            class_name = row[class_name_idx].value if class_name_idx < len(row) else None

            if not team_name or not class_name:
                continue

            team_class = db.query(EduClass).filter(EduClass.name == class_name).first()
            if not team_class:
                if current_user.role != "ADMIN":
                    team_class = db.query(EduClass).filter(
                        EduClass.name == class_name,
                        EduClass.teacher_id == current_user.id
                    ).first()
                else:
                    team_class = db.query(EduClass).filter(EduClass.name == class_name).first()

            if not team_class:
                continue

            members = []
            leader_id = None

            if member1_name_idx is not None and member1_id_idx is not None:
                m1_name = row[member1_name_idx].value if member1_name_idx < len(row) else None
                m1_id = row[member1_id_idx].value if member1_id_idx < len(row) else None
                if m1_name and m1_id:
                    user = db.query(SysUser).filter(
                        SysUser.student_id == str(m1_id),
                        SysUser.role == "STUDENT"
                    ).first()
                    if user:
                        members.append(user.id)

            if member2_name_idx is not None and member2_id_idx is not None:
                m2_name = row[member2_name_idx].value if member2_name_idx < len(row) else None
                m2_id = row[member2_id_idx].value if member2_id_idx < len(row) else None
                if m2_name and m2_id:
                    user = db.query(SysUser).filter(
                        SysUser.student_id == str(m2_id),
                        SysUser.role == "STUDENT"
                    ).first()
                    if user:
                        members.append(user.id)

            if leader_id_idx is not None and leader_name_idx is not None:
                l_id = row[leader_id_idx].value if leader_id_idx < len(row) else None
                l_name = row[leader_name_idx].value if leader_name_idx < len(row) else None
                if l_id:
                    user = db.query(SysUser).filter(
                        SysUser.student_id == str(l_id),
                        SysUser.role == "STUDENT"
                    ).first()
                    if user and user.id in members:
                        leader_id = user.id

            existing = db.query(EduTeam).filter(
                EduTeam.name == team_name,
                EduTeam.class_id == team_class.id
            ).first()

            if existing:
                for mid in members:
                    exist_member = db.query(EduTeamMember).filter(
                        EduTeamMember.team_id == existing.id,
                        EduTeamMember.student_id == mid
                    ).first()
                    if not exist_member:
                        db.add(EduTeamMember(
                            team_id=existing.id,
                            student_id=mid,
                            role="LEADER" if mid == leader_id else "MEMBER"
                        ))
                db.commit()
            else:
                new_team = EduTeam(
                    class_id=team_class.id,
                    name=team_name,
                    teacher_id=team_class.teacher_id,
                    leader_id=leader_id,
                    created_by=current_user.id
                )
                db.add(new_team)
                db.flush()

                for mid in members:
                    db.add(EduTeamMember(
                        team_id=new_team.id,
                        student_id=mid,
                        role="LEADER" if mid == leader_id else "MEMBER"
                    ))
                db.commit()

            teams_to_import.append(team_name)

    except Exception as e:
        try:
            import csv
            text = content.decode('utf-8-sig')
            lines = text.strip().split('\n')
            reader = csv.reader(lines)
            headers = next(reader)

            name_idx = None
            class_name_idx = None
            member1_name_idx = None
            member1_id_idx = None
            member2_name_idx = None
            member2_id_idx = None
            leader_name_idx = None
            leader_id_idx = None

            for i, h in enumerate(headers):
                h_str = h.strip()
                if "团队名称" in h_str:
                    name_idx = i
                elif "班级名称" in h_str:
                    class_name_idx = i
                elif "成员1姓名" in h_str:
                    member1_name_idx = i
                elif "成员1学号" in h_str:
                    member1_id_idx = i
                elif "成员2姓名" in h_str:
                    member2_name_idx = i
                elif "成员2学号" in h_str:
                    member2_id_idx = i
                elif "团队长姓名" in h_str:
                    leader_name_idx = i
                elif "团队长学号" in h_str:
                    leader_id_idx = i

            for row in reader:
                if not row or len(row) < 2:
                    continue
                team_name = row[name_idx] if name_idx is not None and name_idx < len(row) else None
                class_name = row[class_name_idx] if class_name_idx is not None and class_name_idx < len(row) else None

                if not team_name or not class_name:
                    continue

                team_class = db.query(EduClass).filter(EduClass.name == class_name).first()
                if not team_class:
                    if current_user.role != "ADMIN":
                        team_class = db.query(EduClass).filter(
                            EduClass.name == class_name,
                            EduClass.teacher_id == current_user.id
                        ).first()
                    else:
                        team_class = db.query(EduClass).filter(EduClass.name == class_name).first()

                if not team_class:
                    continue

                members = []
                leader_id = None

                if member1_name_idx is not None and member1_id_idx is not None:
                    m1_name = row[member1_name_idx] if member1_name_idx < len(row) else None
                    m1_id = row[member1_id_idx] if member1_id_idx < len(row) else None
                    if m1_name and m1_id:
                        user = db.query(SysUser).filter(
                            SysUser.student_id == str(m1_id),
                            SysUser.role == "STUDENT"
                        ).first()
                        if user:
                            members.append(user.id)

                if member2_name_idx is not None and member2_id_idx is not None:
                    m2_name = row[member2_name_idx] if member2_name_idx < len(row) else None
                    m2_id = row[member2_id_idx] if member2_id_idx < len(row) else None
                    if m2_name and m2_id:
                        user = db.query(SysUser).filter(
                            SysUser.student_id == str(m2_id),
                            SysUser.role == "STUDENT"
                        ).first()
                        if user:
                            members.append(user.id)

                if leader_id_idx is not None and leader_name_idx is not None:
                    l_id = row[leader_id_idx] if leader_id_idx < len(row) else None
                    if l_id:
                        user = db.query(SysUser).filter(
                            SysUser.student_id == str(l_id),
                            SysUser.role == "STUDENT"
                        ).first()
                        if user and user.id in members:
                            leader_id = user.id

                existing = db.query(EduTeam).filter(
                    EduTeam.name == team_name,
                    EduTeam.class_id == team_class.id
                ).first()

                if existing:
                    for mid in members:
                        exist_member = db.query(EduTeamMember).filter(
                            EduTeamMember.team_id == existing.id,
                            EduTeamMember.student_id == mid
                        ).first()
                        if not exist_member:
                            db.add(EduTeamMember(
                                team_id=existing.id,
                                student_id=mid,
                                role="LEADER" if mid == leader_id else "MEMBER"
                            ))
                    db.commit()
                else:
                    new_team = EduTeam(
                        class_id=team_class.id,
                        name=team_name,
                        teacher_id=team_class.teacher_id,
                        leader_id=leader_id,
                        created_by=current_user.id
                    )
                    db.add(new_team)
                    db.flush()

                    for mid in members:
                        db.add(EduTeamMember(
                            team_id=new_team.id,
                            student_id=mid,
                            role="LEADER" if mid == leader_id else "MEMBER"
                        ))
                    db.commit()

                teams_to_import.append(team_name)

        except Exception as csv_e:
            return {"success": False, "message": f"CSV解析失败: {str(csv_e)}"}

    return {
        "success": True,
        "message": f"成功导入 {len(teams_to_import)} 个团队",
        "teams": teams_to_import
    }


@router.get("/students", response_model=List[StudentOverviewResponse])
def get_team_students_overview(
    class_id: Optional[str] = Query(None, description="班级ID筛选"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取学生归属概览"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    class_query = db.query(EduClass)
    if current_user.role != "ADMIN":
        class_query = class_query.filter(EduClass.teacher_id == current_user.id)
    class_id_value = parse_class_id(class_id)
    if class_id_value:
        class_query = class_query.filter(EduClass.id == class_id_value)
    classes = class_query.all()
    sync_teams_from_works_for_classes(db, current_user, classes)
    class_ids = [c.id for c in classes]
    class_map = {c.id: c for c in classes}

    if not class_ids:
        return []

    result: List[StudentOverviewResponse] = []
    used_user_ids = set()

    teams = db.query(EduTeam).filter(EduTeam.class_id.in_(class_ids)).order_by(EduTeam.id.asc()).all()
    team_ids = [t.id for t in teams]

    members = db.query(EduTeamMember).filter(EduTeamMember.team_id.in_(team_ids)).all() if team_ids else []
    members_by_team = {}
    all_member_student_ids = set()
    for m in members:
        members_by_team.setdefault(m.team_id, []).append(m)
        if m.student_id:
            all_member_student_ids.add(int(m.student_id))

    member_users = db.query(SysUser).filter(SysUser.id.in_(list(all_member_student_ids))).all() if all_member_student_ids else []
    member_user_map = {u.id: u for u in member_users}

    for team in teams:
        cls = class_map.get(team.class_id)
        cls_name = cls.name if cls else None

        team_members = members_by_team.get(team.id) or []
        if team_members:
            for m in sorted(team_members, key=lambda x: (0 if x.role == "LEADER" else 1, x.joined_at)):
                user = member_user_map.get(m.student_id)
                student_id_value = int(user.id) if user else int(m.student_id)
                if student_id_value in used_user_ids:
                    continue
                used_user_ids.add(student_id_value)
                result.append(StudentOverviewResponse(
                    student_id=student_id_value,
                    student_name=(user.real_name if user else None),
                    student_username=(user.username if user else None),
                    class_id=team.class_id,
                    class_name=cls_name,
                    team_id=team.id,
                    team_name=team.name,
                    team_role=m.role
                ))
            continue

        work = (
            db.query(ResProjectWork)
            .filter(ResProjectWork.team_id == team.id)
            .filter(ResProjectWork.team_members != None)
            .order_by(ResProjectWork.id.desc())
            .first()
        )
        tokens = split_member_tokens(work.team_members if work else None)
        for idx, token in enumerate(tokens):
            uid = resolve_student_id(db, token)
            user = db.query(SysUser).get(uid) if uid else None
            student_id_value = int(uid) if uid else -(team.id * 1000 + idx + 1)
            if uid and student_id_value in used_user_ids:
                continue
            if uid:
                used_user_ids.add(student_id_value)
            role = "LEADER" if ((team.leader_id and uid == team.leader_id) or (not team.leader_id and idx == 0)) else "MEMBER"
            result.append(StudentOverviewResponse(
                student_id=student_id_value,
                student_name=(user.real_name if user else token),
                student_username=(user.username if user else None),
                class_id=team.class_id,
                class_name=cls_name,
                team_id=team.id,
                team_name=team.name,
                team_role=role
            ))

    class_students = db.query(EduClassStudent).filter(EduClassStudent.class_id.in_(class_ids)).all()
    enrolled_student_ids = [cs.student_id for cs in class_students if cs.student_id]
    enrolled_users = db.query(SysUser).filter(SysUser.id.in_(enrolled_student_ids)).all() if enrolled_student_ids else []
    enrolled_user_map = {u.id: u for u in enrolled_users}

    member_by_student_id = {}
    for m in members:
        if m.student_id in member_by_student_id:
            continue
        member_by_student_id[m.student_id] = m

    team_map = {t.id: t for t in teams}
    for cs in class_students:
        user = enrolled_user_map.get(cs.student_id)
        if not user:
            continue
        if int(user.id) in used_user_ids:
            continue
        m = member_by_student_id.get(cs.student_id)
        team = team_map.get(m.team_id) if m else None
        used_user_ids.add(int(user.id))
        result.append(StudentOverviewResponse(
            student_id=int(user.id),
            student_name=user.real_name,
            student_username=user.username,
            class_id=cs.class_id,
            class_name=class_map.get(cs.class_id).name if class_map.get(cs.class_id) else None,
            team_id=team.id if team else None,
            team_name=team.name if team else None,
            team_role=m.role if m else None
        ))

    result.sort(key=lambda r: (r.class_id or 0, r.team_id or 10**9, 0 if r.team_role == "LEADER" else 1, (r.student_username or ""), (r.student_name or "")))
    return result

@router.get("/{team_id}", response_model=TeamResponse)
def get_team(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取团队详情"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    team = db.query(EduTeam).filter(
        EduTeam.id == team_id,
        EduTeam.teacher_id == current_user.id
    ).first()
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在或无权限")

    edu_class = db.query(EduClass).get(team.class_id)
    member_count = db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).count()
    leader_name = None
    if team.leader_id:
        leader = db.query(SysUser).get(team.leader_id)
        leader_name = leader.real_name if leader else None

    return TeamResponse(
        id=team.id,
        class_id=team.class_id,
        class_name=edu_class.name if edu_class else None,
        teacher_id=team.teacher_id,
        leader_id=team.leader_id,
        leader_name=leader_name,
        name=team.name,
        description=team.description,
        member_count=member_count, created_by=team.created_by,
        created_at=team.created_at
    )


@router.put("/{team_id}", response_model=TeamResponse)
def update_team(
    team_id: int,
    team_update: TeamUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """修改团队信息"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    team = db.query(EduTeam).filter(
        EduTeam.id == team_id,
        EduTeam.teacher_id == current_user.id
    ).first()
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在或无权限")

    if team_update.name is not None:
        team.name = team_update.name
    if team_update.description is not None:
        team.description = team_update.description
    if team_update.leader_id is not None:
        # 验证是班级学生
        member = db.query(EduTeamMember).filter(
            EduTeamMember.team_id == team.id,
            EduTeamMember.student_id == team_update.leader_id
        ).first()
        if not member:
            raise HTTPException(status_code=400, detail="团队成员中不存在该学生")
        team.leader_id = team_update.leader_id

    db.commit()
    db.refresh(team)

    edu_class = db.query(EduClass).get(team.class_id)
    member_count = db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).count()
    leader_name = None
    if team.leader_id:
        leader = db.query(SysUser).get(team.leader_id)
        leader_name = leader.real_name if leader else None

    return TeamResponse(
        id=team.id,
        class_id=team.class_id,
        class_name=edu_class.name if edu_class else None,
        teacher_id=team.teacher_id,
        leader_id=team.leader_id,
        leader_name=leader_name,
        name=team.name,
        description=team.description,
        member_count=member_count, created_by=team.created_by,
        created_at=team.created_at
    )


@router.delete("/{team_id}")
def delete_team(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除团队"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    team = db.query(EduTeam).filter(
        EduTeam.id == team_id,
        EduTeam.teacher_id == current_user.id
    ).first()
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在或无权限")

    # 删除团队成员
    db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).delete()
    # 删除团队
    db.delete(team)
    db.commit()

    return {"message": "团队已删除"}


# ==================== 团队成员管理 ====================
@router.post("/{team_id}/members", response_model=TeamMemberResponse)
def add_team_member(
    team_id: int,
    member: TeamMemberAdd,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """添加团队成员"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    team = db.query(EduTeam).filter(
        EduTeam.id == team_id,
        EduTeam.teacher_id == current_user.id
    ).first()
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在或无权限")

    # 验证是班级学生
    class_student = db.query(EduClassStudent).filter(
        EduClassStudent.class_id == team.class_id,
        EduClassStudent.student_id == member.student_id
    ).first()
    if not class_student:
        raise HTTPException(status_code=400, detail="该学生不在班级中")

    # 检查是否已是成员
    existing = db.query(EduTeamMember).filter(
        EduTeamMember.team_id == team_id,
        EduTeamMember.student_id == member.student_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该学生已是团队成员")

    new_member = EduTeamMember(
        team_id=team_id,
        student_id=member.student_id,
        role=member.role
    )
    db.add(new_member)
    db.commit()
    db.refresh(new_member)

    student = db.query(SysUser).get(member.student_id)

    return TeamMemberResponse(
        id=new_member.id,
        team_id=new_member.team_id,
        student_id=new_member.student_id,
        student_name=student.real_name if student else None,
        student_username=student.username if student else None,
        role=new_member.role,
        joined_at=new_member.joined_at
    )


@router.get("/{team_id}/members", response_model=List[TeamMemberResponse])
def get_team_members(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取团队成员列表"""
    team = db.query(EduTeam).filter(EduTeam.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在")

    # 教师只能看自己的，学生可以看班级的
    if current_user.role == "STUDENT":
        # 学生只能看自己班级的团队
        class_student = db.query(EduClassStudent).filter(
            EduClassStudent.class_id == team.class_id,
            EduClassStudent.student_id == current_user.id
        ).first()
        if not class_student:
            raise HTTPException(status_code=403, detail="无权限")
    elif current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    members = db.query(EduTeamMember).filter(EduTeamMember.team_id == team_id).all()
    if not members:
        work = (
            db.query(ResProjectWork)
            .filter(ResProjectWork.team_id == team_id)
            .filter(ResProjectWork.team_members != None)
            .order_by(ResProjectWork.id.desc())
            .first()
        )
        tokens = split_member_tokens(work.team_members if work else None)
        fallback = []
        for idx, name in enumerate(tokens):
            if not name:
                continue
            fallback.append(TeamMemberResponse(
                id=-(idx + 1),
                team_id=team_id,
                student_id=0,
                student_name=name,
                student_username=None,
                role="LEADER" if idx == 0 else "MEMBER",
                joined_at=team.created_at
            ))
        return fallback

    result = []
    for m in members:
        student = db.query(SysUser).get(m.student_id)
        result.append(TeamMemberResponse(
            id=m.id,
            team_id=m.team_id,
            student_id=m.student_id,
            student_name=student.real_name if student else None,
            student_username=student.username if student else None,
            role=m.role,
            joined_at=m.joined_at
        ))

    return result


@router.delete("/{team_id}/members/{student_id}")
def remove_team_member(
    team_id: int,
    student_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """移除团队成员"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    team = db.query(EduTeam).filter(
        EduTeam.id == team_id,
        EduTeam.teacher_id == current_user.id
    ).first()
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在或无权限")

    member = db.query(EduTeamMember).filter(
        EduTeamMember.team_id == team_id,
        EduTeamMember.student_id == student_id
    ).first()
    if not member:
        raise HTTPException(status_code=404, detail="成员不存在")

    # 如果是团队长，需要先更换团队长
    if team.leader_id == student_id:
        raise HTTPException(status_code=400, detail="请先更换团队长再移除成员")

    db.delete(member)
    db.commit()

    return {"message": "成员已移除"}


@router.get("/class/{class_id}/students")
def get_class_students(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取班级中学生列表（用于添加团队成员）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    # 验证班级属于该教师
    edu_class = db.query(EduClass).filter(
        EduClass.id == class_id,
        EduClass.teacher_id == current_user.id
    ).first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在或无权限")

    # 获取班级学生
    class_students = db.query(EduClassStudent).filter(
        EduClassStudent.class_id == class_id
    ).all()

    student_ids = [cs.student_id for cs in class_students]
    students = db.query(SysUser).filter(SysUser.id.in_(student_ids)).all()

    # 获取已存在的团队成员
    teams = db.query(EduTeam).filter(EduTeam.class_id == class_id).all()
    team_ids = [t.id for t in teams]
    existing_members = db.query(EduTeamMember).filter(
        EduTeamMember.team_id.in_(team_ids)
    ).all()
    member_student_ids = {m.student_id for m in existing_members}

    result = []
    for s in students:
        result.append({
            "id": s.id,
            "username": s.username,
            "real_name": s.real_name,
            "is_in_team": s.id in member_student_ids
        })

    return result


# ==================== 学生端API ====================
class StudentTeamCreate(BaseModel):
    class_id: int
    name: str
    description: Optional[str] = None


class StudentTeamJoin(BaseModel):
    team_id: int
    student_id: int


class TeamMemberSimple(BaseModel):
    student_id: int
    student_name: Optional[str] = None
    student_username: Optional[str] = None
    role: str

    class Config:
        from_attributes = True


class StudentTeamResponse(BaseModel):
    id: int
    class_id: int
    class_name: Optional[str] = None
    teacher_id: Optional[int] = None
    leader_id: Optional[int] = None
    leader_name: Optional[str] = None
    name: str
    description: Optional[str]
    member_count: int = 0
    members: List[TeamMemberSimple] = []
    created_by: Optional[int] = None
    created_at: datetime
    is_my_team: bool = False
    my_role: Optional[str] = None

    class Config:
        from_attributes = True


@router.post("/student/create", response_model=StudentTeamResponse)
def student_create_team(
    team: StudentTeamCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生创建团队"""
    if current_user.role != "STUDENT":
        raise HTTPException(status_code=403, detail="只有学生可以创建团队")

    # 验证班级存在且学生属于该班级
    class_student = db.query(EduClassStudent).filter(
        EduClassStudent.class_id == team.class_id,
        EduClassStudent.student_id == current_user.id
    ).first()
    if not class_student:
        raise HTTPException(status_code=400, detail="您不在该班级中")

    # 检查是否已有团队
    existing_membership = db.query(EduTeamMember).join(EduTeam).filter(
        EduTeam.class_id == team.class_id,
        EduTeamMember.student_id == current_user.id
    ).first()
    if existing_membership:
        raise HTTPException(status_code=400, detail="您已在本班加入团队")

    # 获取班级信息
    edu_class = db.query(EduClass).get(team.class_id)

    # 创建团队，创建者即为团队长
    new_team = EduTeam(
        class_id=team.class_id,
        teacher_id=edu_class.teacher_id,
        leader_id=current_user.id,
        created_by=current_user.id,
        name=team.name,
        description=team.description
    )
    db.add(new_team)
    db.flush()

    # 添加创建者为团队长成员
    member = EduTeamMember(
        team_id=new_team.id,
        student_id=current_user.id,
        role="LEADER"
    )
    db.add(member)
    db.commit()
    db.refresh(new_team)

    return StudentTeamResponse(
        id=new_team.id,
        class_id=new_team.class_id,
        class_name=edu_class.name,
        teacher_id=new_team.teacher_id,
        leader_id=new_team.leader_id,
        leader_name=current_user.real_name,
        name=new_team.name,
        description=new_team.description,
        member_count=1,
        created_by=new_team.created_by,
        created_at=new_team.created_at,
        is_my_team=True,
        my_role="LEADER"
    )


@router.post("/student/join", response_model=StudentTeamResponse)
def student_join_team(
    data: StudentTeamJoin,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生加入团队"""
    if current_user.role != "STUDENT":
        raise HTTPException(status_code=403, detail="只有学生可以加入团队")

    team = db.query(EduTeam).filter(EduTeam.id == data.team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在")

    # 验证学生属于该班级
    class_student = db.query(EduClassStudent).filter(
        EduClassStudent.class_id == team.class_id,
        EduClassStudent.student_id == current_user.id
    ).first()
    if not class_student:
        raise HTTPException(status_code=400, detail="您不在该班级中")

    # 检查是否已是成员
    existing = db.query(EduTeamMember).filter(
        EduTeamMember.team_id == data.team_id,
        EduTeamMember.student_id == current_user.id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="您已是团队成员")

    # 检查是否已在其他团队
    existing_membership = db.query(EduTeamMember).join(EduTeam).filter(
        EduTeam.class_id == team.class_id,
        EduTeamMember.student_id == current_user.id
    ).first()
    if existing_membership:
        raise HTTPException(status_code=400, detail="您已在本班加入其他团队")

    # 添加为成员
    member = EduTeamMember(
        team_id=data.team_id,
        student_id=current_user.id,
        role="MEMBER"
    )
    db.add(member)
    db.commit()

    edu_class = db.query(EduClass).get(team.class_id)
    leader = db.query(SysUser).get(team.leader_id) if team.leader_id else None
    member_count = db.query(EduTeamMember).filter(EduTeamMember.team_id == team.id).count()

    return StudentTeamResponse(
        id=team.id,
        class_id=team.class_id,
        class_name=edu_class.name if edu_class else None,
        teacher_id=team.teacher_id,
        leader_id=team.leader_id,
        leader_name=leader.real_name if leader else None,
        name=team.name,
        description=team.description,
        member_count=member_count,
        created_by=team.created_by,
        created_at=team.created_at,
        is_my_team=True,
        my_role="MEMBER"
    )


@router.delete("/student/leave/{team_id}")
def student_leave_team(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生退出团队"""
    if current_user.role != "STUDENT":
        raise HTTPException(status_code=403, detail="只有学生可以退出团队")

    team = db.query(EduTeam).filter(EduTeam.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="团队不存在")

    member = db.query(EduTeamMember).filter(
        EduTeamMember.team_id == team_id,
        EduTeamMember.student_id == current_user.id
    ).first()
    if not member:
        raise HTTPException(status_code=400, detail="您不是团队成员")

    # 如果是团队长，需要先转让队长
    if team.leader_id == current_user.id:
        # 检查是否还有其他成员
        other_members = db.query(EduTeamMember).filter(
            EduTeamMember.team_id == team_id,
            EduTeamMember.student_id != current_user.id
        ).first()
        if other_members:
            raise HTTPException(status_code=400, detail="请先转让队长再退出团队")
        # 没有其他成员，直接删除团队
        db.query(EduTeamMember).filter(EduTeamMember.team_id == team_id).delete()
        db.delete(team)
    else:
        db.delete(member)

    db.commit()
    return {"message": "已退出团队"}


@router.get("/student/my-teams", response_model=List[StudentTeamResponse])
def student_get_my_teams(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取我的团队列表"""
    if current_user.role != "STUDENT":
        raise HTTPException(status_code=403, detail="只有学生可以查看")

    # 获取学生所在班级的团队
    class_students = db.query(EduClassStudent).filter(
        EduClassStudent.student_id == current_user.id
    ).all()
    class_ids = [cs.class_id for cs in class_students]

    if not class_ids:
        return []

    # 获取所有班级团队
    teams = db.query(EduTeam).filter(EduTeam.class_id.in_(class_ids)).order_by(EduTeam.created_at.desc()).all()

    # 获取学生加入的团队ID
    memberships = db.query(EduTeamMember).filter(
        EduTeamMember.student_id == current_user.id
    ).all()
    my_team_ids = {m.team_id: m.role for m in memberships}

    # 批量获取团队成员
    team_ids = [t.id for t in teams]
    all_members = []
    if team_ids:
        all_members = db.query(EduTeamMember).filter(EduTeamMember.team_id.in_(team_ids)).all()
    # 构建成员映射: team_id -> [members]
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
        edu_class = db.query(EduClass).get(team.class_id)
        leader = db.query(SysUser).get(team.leader_id) if team.leader_id else None

        is_my = team.id in my_team_ids
        my_role = my_team_ids.get(team.id)

        # 构建成员列表
        team_members = members_by_team.get(team.id, [])
        member_list = []
        for m in team_members:
            student = student_map.get(m.student_id)
            member_list.append(TeamMemberSimple(
                student_id=m.student_id,
                student_name=student.real_name if student else None,
                student_username=student.username if student else None,
                role=m.role or "MEMBER"
            ))
        # 按角色排序：队长在前
        member_list.sort(key=lambda x: (0 if x.role == "LEADER" else 1, x.student_name or ""))

        result.append(StudentTeamResponse(
            id=team.id,
            class_id=team.class_id,
            class_name=edu_class.name if edu_class else None,
            teacher_id=team.teacher_id,
            leader_id=team.leader_id,
            leader_name=leader.real_name if leader else None,
            name=team.name,
            description=team.description,
            member_count=len(member_list),
            members=member_list,
            created_by=team.created_by,
            created_at=team.created_at,
            is_my_team=is_my,
            my_role=my_role
        ))

    return result
