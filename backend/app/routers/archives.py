from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, BackgroundTasks, Form
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Union, Dict
from datetime import datetime
from pathlib import Path
import os
import shutil
import zipfile
import io
import json
import uuid
import re
import mimetypes
import subprocess
import tempfile
from urllib.parse import quote
from backend.app.models.models import (
    EduTeam, EduTeamMember, SysUser, EduClass, EduClassStudent,
    ResProjectWork, EduSemester, DefenseFlow, get_db
)
from backend.app.routers.auth import get_current_user, pwd_context
from backend.app.config import UPLOAD_DIR
from backend.app.utils.cos_utils import cos_uploader, get_cos_config, upload_to_cos, get_presigned_url

router = APIRouter(prefix="/api/v1/archives", tags=["归档管理"])

# 作品文件存储目录
BASE_DIR = Path(__file__).resolve().parents[3]
WORKS_DIR = BASE_DIR / "backend" / "uploads" / "works"
UPLOADS_DIR = BASE_DIR / "backend" / "uploads"

# 允许的文件扩展名白名单
ALLOWED_EXTENSIONS = {'.ppt', '.pptx', '.doc', '.docx', '.pdf', '.zip', '.rar', '.mp4', '.avi', '.mov', '.png', '.jpg', '.jpeg', '.gif', '.py', '.java', '.js', '.html', '.css', '.txt', '.md', '.xls', '.xlsx'}


def validate_file_extension(filename: Optional[str]) -> bool:
    """验证文件扩展名是否在白名单中"""
    if not filename:
        return False
    ext = Path(filename).suffix.lower()
    return ext in ALLOWED_EXTENSIONS


def _is_under_uploads_root(p: Path) -> bool:
    try:
        return str(p.resolve()).startswith(str(UPLOADS_DIR.resolve()))
    except Exception:
        return False


def _resolve_archive_file(path_value: str) -> Path:
    raw = str(path_value or "").strip()
    if not raw:
        raise HTTPException(status_code=400, detail="缺少文件路径")

    p = Path(raw)
    if p.is_absolute():
        resolved = p.resolve()
        if not _is_under_uploads_root(resolved):
            raise HTTPException(status_code=403, detail="禁止访问该路径")
        return resolved

    direct = (WORKS_DIR / p).resolve()
    if direct.exists():
        if not _is_under_uploads_root(direct):
            raise HTTPException(status_code=403, detail="禁止访问该路径")
        return direct

    filename = p.name
    if filename:
        matches: List[Path] = []
        try:
            for f in WORKS_DIR.rglob("*"):
                if not f.is_file():
                    continue
                name = f.name
                if name == filename or name.endswith("_" + filename) or name.endswith(filename):
                    matches.append(f.resolve())
                    if len(matches) >= 5:
                        break
        except Exception:
            matches = []
        matches = [m for m in matches if _is_under_uploads_root(m)]
        if matches:
            matches.sort(key=lambda x: len(str(x)))
            return matches[0]

    raise HTTPException(status_code=404, detail="文件不存在")


def _build_content_disposition(filename: str, disposition: str) -> str:
    ascii_name = filename.encode("ascii", "ignore").decode("ascii") or "download"
    encoded_name = quote(filename)
    return f'{disposition}; filename="{ascii_name}"; filename*=UTF-8\'\'{encoded_name}'


def _resolve_soffice_path() -> Optional[str]:
    env_path = os.environ.get("SOFFICE_PATH", "").strip()
    if env_path:
        env_candidate = Path(env_path)
        if env_candidate.is_dir():
            for name in ["soffice.exe", "soffice.com", "soffice"]:
                candidate = env_candidate / name
                if candidate.exists():
                    return str(candidate)
        if env_candidate.exists():
            return str(env_candidate)

    soffice = shutil.which("soffice") or shutil.which("soffice.exe") or shutil.which("soffice.com")
    if soffice:
        return soffice

    registry_path = _resolve_soffice_from_registry()
    if registry_path:
        return registry_path

    candidates = [
        Path("C:/Program Files/LibreOffice/program/soffice.exe"),
        Path("C:/Program Files/LibreOffice/program/soffice.com"),
        Path("C:/Program Files (x86)/LibreOffice/program/soffice.exe"),
        Path("C:/Program Files (x86)/LibreOffice/program/soffice.com")
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def _resolve_soffice_from_registry() -> Optional[str]:
    try:
        import winreg
    except Exception:
        return None

    locations = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\LibreOffice\LibreOffice"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\LibreOffice\UNO\InstallPath"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\LibreOffice\LibreOffice"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\LibreOffice\UNO\InstallPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\LibreOffice\LibreOffice"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\LibreOffice\UNO\InstallPath")
    ]
    value_names = ["Path", "InstallPath", ""]
    for root, subkey in locations:
        try:
            key = winreg.OpenKey(root, subkey)
        except Exception:
            continue
        for value_name in value_names:
            try:
                value, _ = winreg.QueryValueEx(key, value_name)
                if not value:
                    continue
                base = Path(str(value))
                if base.is_dir():
                    for name in ["soffice.exe", "soffice.com", "soffice"]:
                        candidate = base / "program" / name if (base / "program").exists() else base / name
                        if candidate.exists():
                            return str(candidate)
            except Exception:
                continue
    return None


def _iter_work_file_paths(work: ResProjectWork) -> List[str]:
    paths: List[str] = []
    for v in [work.doc_url, work.ppt_url, work.video_url, work.code_url]:
        if v:
            paths.append(str(v))
    if getattr(work, "image_urls", None):
        raw = str(work.image_urls or "")
        if raw:
            parts = [p.strip() for p in raw.split(",") if p and str(p).strip()]
            paths.extend(parts)
    raw_other = getattr(work, "other_files", None)
    if raw_other:
        other_list: List[str] = []
        if isinstance(raw_other, list):
            other_list = [str(x) for x in raw_other if x]
        else:
            try:
                parsed = json.loads(raw_other) if isinstance(raw_other, str) else []
            except Exception:
                parsed = []
            if isinstance(parsed, list):
                other_list = [str(x) for x in parsed if x]
        paths.extend(other_list)
    return paths


def _work_has_folder_segment(work: ResProjectWork, folder: str) -> bool:
    seg = f"/{folder}/"
    for p in _iter_work_file_paths(work):
        s = str(p or "").replace("\\", "/")
        if not s:
            continue
        if seg in s or s.startswith(folder + "/") or s.endswith("/" + folder):
            return True
    return False


def _infer_is_team_work(work: ResProjectWork) -> bool:
    if _work_has_folder_segment(work, "团队"):
        return True
    if _work_has_folder_segment(work, "个人"):
        return False
    wt = (work.work_type or "").strip().upper()
    return wt == "TEAM" and work.team_id is not None


def _convert_office_to_pdf(source: Path) -> tuple[Path, Path]:
    soffice = _resolve_soffice_path()
    if not soffice:
        raise HTTPException(status_code=503, detail="在线预览转换服务不可用")
    tmp_dir = Path(tempfile.mkdtemp())
    result = subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(tmp_dir), str(source)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    if result.returncode != 0:
        raise HTTPException(status_code=500, detail="在线预览转换失败")
    pdf_path = tmp_dir / f"{source.stem}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=500, detail="在线预览转换失败")
    return pdf_path, tmp_dir


# ==================== Pydantic Models ====================
def _contains_cjk(text: str) -> bool:
    return bool(re.search(r'[\u4e00-\u9fff]', text or ''))


def _fix_zip_filename(name: str, info: zipfile.ZipInfo) -> str:
    if not name:
        return name
    if info.flag_bits & 0x800:
        return name
    try:
        raw = name.encode('cp437')
    except Exception:
        return name
    for enc in ('utf-8', 'gb18030', 'gbk', 'big5'):
        try:
            decoded = raw.decode(enc)
        except Exception:
            continue
        if _contains_cjk(decoded):
            return decoded
    return name
class BatchArchiveRequest(BaseModel):
    class_id: int
    work_type: Optional[str] = None  # INDIVIDUAL / TEAM
    archive_semester: str  # 归档学期，如 "2025年秋季学期"


class ArchiveStatusResponse(BaseModel):
    class_id: int
    class_name: str
    total_works: int
    archived_works: int
    individual_works: int
    team_works: int


class WorkArchiveResponse(BaseModel):
    id: int
    title: str
    work_type: str
    is_archived: bool
    archive_time: Optional[datetime] = None
    archive_semester: Optional[str] = None
    uploader_name: Optional[str] = None
    team_name: Optional[str] = None
    team_members: Optional[str] = None
    teacher_name: Optional[str] = None
    ppt_url: Optional[str] = None
    doc_url: Optional[str] = None
    video_url: Optional[str] = None
    code_url: Optional[str] = None
    other_files: Optional[str] = None
    # 评委分数
    judge1_name: Optional[str] = None
    judge1_score: Optional[float] = None
    judge2_name: Optional[str] = None
    judge2_score: Optional[float] = None
    final_score: Optional[float] = None


class WorkDetailResponse(BaseModel):
    id: int
    class_id: int
    title: str
    work_type: Optional[str] = None
    is_archived: bool
    archive_time: Optional[datetime] = None
    archive_semester: Optional[str] = None
    uploader_id: Optional[int] = None
    uploader_name: Optional[str] = None
    team_id: Optional[int] = None
    team_name: Optional[str] = None
    team_members: Optional[str] = None
    teacher_name: Optional[str] = None
    description: Optional[str] = None
    file_url: Optional[str] = None
    ppt_url: Optional[str] = None
    doc_url: Optional[str] = None
    video_url: Optional[str] = None
    code_url: Optional[str] = None
    image_urls: Optional[str] = None
    other_files: Optional[str] = None
    created_at: Optional[datetime] = None
    upload_mode: Optional[str] = None
    audit_status: Optional[str] = None
    is_downloadable: Optional[bool] = None
    judge1_name: Optional[str] = None
    judge1_score: Optional[float] = None
    judge2_name: Optional[str] = None
    judge2_score: Optional[float] = None
    final_score: Optional[float] = None

    class Config:
        from_attributes = True


class WorkUpdateRequest(BaseModel):
    title: Optional[str] = None
    work_type: Optional[str] = None
    is_archived: Optional[bool] = None
    archive_semester: Optional[str] = None
    team_id: Optional[int] = None
    team_members: Optional[str] = None
    teacher_name: Optional[str] = None
    description: Optional[str] = None
    file_url: Optional[str] = None
    ppt_url: Optional[str] = None
    doc_url: Optional[str] = None
    video_url: Optional[str] = None
    code_url: Optional[str] = None
    image_urls: Optional[List[str]] = None
    judge1_name: Optional[str] = None
    judge1_score: Optional[float] = None
    judge2_name: Optional[str] = None
    judge2_score: Optional[float] = None
    final_score: Optional[float] = None
    other_files: Optional[List[Union[str, dict]]] = None


class WorkCreateRequest(BaseModel):
    class_id: int
    title: str
    work_type: str = "INDIVIDUAL"
    is_archived: bool = True
    archive_semester: Optional[str] = None
    team_id: Optional[int] = None
    team_members: Optional[str] = None
    description: Optional[str] = None


class WorkBatchUpdateRequest(BaseModel):
    ids: List[int]
    is_archived: Optional[bool] = None
    archive_semester: Optional[str] = None


class WorkBatchDeleteRequest(BaseModel):
    ids: List[int]


class ExcelImportRequest(BaseModel):
    class_id: int
    archive_semester: str
    works: List[dict]


# ==================== 归档管理接口 ====================
@router.post("/batch-archive")
def batch_archive(
    request: BatchArchiveRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """批量标记归档"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="只有教师可以归档")

    # 验证班级存在且属于该教师（管理员可操作所有班级）
    class_query = db.query(EduClass).filter(EduClass.id == request.class_id)
    if current_user.role != "ADMIN":
        class_query = class_query.filter(EduClass.teacher_id == current_user.id)
    edu_class = class_query.first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在或无权限")

    # 构建查询
    works = db.query(ResProjectWork).filter(ResProjectWork.class_id == request.class_id).all()
    work_type = (request.work_type or "").strip().upper()
    if work_type == "TEAM":
        works = [w for w in works if _infer_is_team_work(w)]
    elif work_type == "INDIVIDUAL":
        works = [w for w in works if not _infer_is_team_work(w)]
    elif work_type:
        works = [w for w in works if (w.work_type or "").strip().upper() == work_type]
    if not works:
        return {
            "message": "当前班级暂无可归档作品",
            "total": 0,
            "archived": 0
        }

    now = datetime.now()
    archived_count = 0
    for work in works:
        if not work.is_archived:
            work.is_archived = True
            work.archive_time = now
            work.archive_semester = request.archive_semester
            archived_count += 1

    db.commit()

    return {
        "message": f"成功归档 {archived_count} 个作品",
        "total": len(works),
        "archived": archived_count
    }


# 管理员查看所有老师的班级列表
class TeacherClassesResponse(BaseModel):
    teacher_id: int
    teacher_name: str
    classes: List[ArchiveStatusResponse]


@router.get("/teacher-classes", response_model=List[TeacherClassesResponse])
def get_teacher_classes(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """管理员查看所有老师的班级列表（包含各班级作品统计）"""
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="仅管理员可访问")

    # 获取所有教师
    teachers = db.query(SysUser).filter(SysUser.role == "TEACHER").all()

    result = []
    for teacher in teachers:
        classes = db.query(EduClass).filter(EduClass.teacher_id == teacher.id).all()
        
        class_list = []
        for cls in classes:
            works = db.query(ResProjectWork).filter(ResProjectWork.class_id == cls.id).all()
            total = len(works)
            archived = sum(1 for w in works if w.is_archived)
            individual = sum(1 for w in works if not _infer_is_team_work(w))
            team = total - individual

            class_list.append(ArchiveStatusResponse(
                class_id=cls.id,
                class_name=cls.name,
                total_works=total,
                archived_works=archived,
                individual_works=individual,
                team_works=team
            ))

        result.append(TeacherClassesResponse(
            teacher_id=teacher.id,
            teacher_name=teacher.real_name or teacher.username,
            classes=class_list
        ))

    return result


@router.get("/class-status", response_model=List[ArchiveStatusResponse])
def get_class_archive_status(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取班级归档状态统计"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    # 获取教师负责的班级
    classes = db.query(EduClass).filter(EduClass.teacher_id == current_user.id).all()

    result = []
    for cls in classes:
        works = db.query(ResProjectWork).filter(ResProjectWork.class_id == cls.id).all()
        total = len(works)
        archived = sum(1 for w in works if w.is_archived)
        individual = sum(1 for w in works if not _infer_is_team_work(w))
        team = total - individual

        result.append(ArchiveStatusResponse(
            class_id=cls.id,
            class_name=cls.name,
            total_works=total,
            archived_works=archived,
            individual_works=individual,
            team_works=team
        ))

    return result


@router.get("/works", response_model=List[WorkArchiveResponse])
def get_archived_works(
    class_id: int,
    is_archived: Optional[bool] = Query(None),
    work_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取作品列表（支持归档筛选）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    # 验证班级属于该教师
    class_query = db.query(EduClass).filter(EduClass.id == class_id)
    if current_user.role != "ADMIN":
        class_query = class_query.filter(EduClass.teacher_id == current_user.id)
    edu_class = class_query.first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在或无权限")
    teacher = db.query(SysUser).get(edu_class.teacher_id) if edu_class.teacher_id else None
    teacher_name = teacher.real_name if teacher else None

    query = db.query(ResProjectWork).filter(ResProjectWork.class_id == class_id)
    if is_archived is not None:
        query = query.filter(ResProjectWork.is_archived == is_archived)
    normalized_work_type = (work_type or "").strip().upper()
    works = query.order_by(ResProjectWork.created_at.desc()).all()
    if normalized_work_type == "TEAM":
        works = [w for w in works if _infer_is_team_work(w)]
    elif normalized_work_type == "INDIVIDUAL":
        works = [w for w in works if not _infer_is_team_work(w)]
    elif normalized_work_type:
        works = [w for w in works if (w.work_type or "").strip().upper() == normalized_work_type]
    work_ids = [w.id for w in works]
    score_map = {}
    if work_ids:
        flows = (
            db.query(DefenseFlow)
            .filter(DefenseFlow.project_id.in_(work_ids))
            .order_by(DefenseFlow.id.desc())
            .all()
        )
        for flow in flows:
            if flow.project_id in score_map:
                continue
            score_map[flow.project_id] = float(flow.final_score) if flow.final_score is not None else None

    result = []
    for work in works:
        uploader = db.query(SysUser).get(work.uploader_id) if work.uploader_id else None
        team_name = None
        is_team = _infer_is_team_work(work)
        if work.team_id:
            team = db.query(EduTeam).get(work.team_id)
            team_name = team.name if team else None
        uploader_name = uploader.real_name if uploader else None
        if not is_team and work.team_members:
            team_members_text = str(work.team_members).strip()
            if team_members_text:
                uploader_name = team_members_text
        if uploader_name == teacher_name and work.team_members:
            team_members_text = str(work.team_members).strip()
            if team_members_text:
                uploader_name = team_members_text

        # 将 COS URL 转换为预签名 URL
        def to_signed_url(url):
            if not url or not url.startswith('http'):
                return url
            if not cos_uploader.enabled:
                return url
            try:
                if 'cos.' in url:
                    key = url.split('.cos.')[1].split('/', 1)[1] if '/' in url.split('.cos.')[1] else ''
                    if key:
                        success, signed, err = get_presigned_url(key)
                        if success:
                            return signed
            except Exception:
                pass
            return url
        
        result.append(WorkArchiveResponse(
            id=work.id,
            title=work.title,
            work_type="TEAM" if is_team else "INDIVIDUAL",
            is_archived=work.is_archived,
            archive_time=work.archive_time,
            archive_semester=work.archive_semester,
            uploader_name=uploader_name,
            team_name=team_name,
            team_members=work.team_members,
            teacher_name=work.teacher_name or teacher_name,
            ppt_url=to_signed_url(work.ppt_url),
            doc_url=to_signed_url(work.doc_url),
            video_url=to_signed_url(work.video_url),
            code_url=to_signed_url(work.code_url),
            other_files=work.other_files,
            judge1_name=work.judge1_name,
            judge1_score=float(work.judge1_score) if work.judge1_score is not None else None,
            judge2_name=work.judge2_name,
            judge2_score=float(work.judge2_score) if work.judge2_score is not None else None,
            final_score=float(work.final_score) if work.final_score is not None else (score_map.get(work.id) if score_map.get(work.id) else None)
        ))

    return result


@router.get("/my-works", response_model=List[WorkArchiveResponse])
def get_my_works(
    class_id: Optional[int] = Query(None),
    work_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取本人相关作品（学生查看个人/团队作品，教师查看班级作品）及最终得分"""
    # 学生和教师都可以访问
    if current_user.role not in ["STUDENT", "TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限访问")

    # 学生需要验证班级权限
    if current_user.role == "STUDENT":
        if class_id:
            class_student = db.query(EduClassStudent).filter(
                EduClassStudent.class_id == class_id,
                EduClassStudent.student_id == current_user.id
            ).first()
            if not class_student:
                return []
    elif current_user.role == "TEACHER":
        if class_id:
            edu_class = db.query(EduClass).filter(EduClass.id == class_id, EduClass.teacher_id == current_user.id).first()
            if not edu_class:
                raise HTTPException(status_code=404, detail="班级不存在或无权限")

    # 获取用户的团队ID
    team_ids_query = (
        db.query(EduTeamMember.team_id)
        .join(EduTeam, EduTeam.id == EduTeamMember.team_id)
        .filter(EduTeamMember.student_id == current_user.id)
    )
    if class_id:
        team_ids_query = team_ids_query.filter(EduTeam.class_id == class_id)
    team_ids = [row[0] for row in team_ids_query.all()]

    query = db.query(ResProjectWork)
    if class_id:
        query = query.filter(ResProjectWork.class_id == class_id)
    if work_type:
        query = query.filter(ResProjectWork.work_type == work_type)

    # 教师查看班级所有作品，学生查看自己的
    if current_user.role == "TEACHER" or current_user.role == "ADMIN":
        # 教师查看班级所有作品
        pass
    else:
        # 学生查看自己的作品
        name_for_match = (current_user.real_name or current_user.username or "").strip()
        match_conditions = [ResProjectWork.uploader_id == current_user.id]
        if team_ids:
            match_conditions.append(ResProjectWork.team_id.in_(team_ids))
        if name_for_match:
            match_conditions.append(ResProjectWork.team_members.ilike(f"%{name_for_match}%"))
        query = query.filter(or_(*match_conditions))

    works = query.order_by(ResProjectWork.created_at.desc()).all()
    work_ids = [w.id for w in works]
    score_map = {}
    if work_ids:
        flows = (
            db.query(DefenseFlow)
            .filter(DefenseFlow.project_id.in_(work_ids))
            .order_by(DefenseFlow.id.desc())
            .all()
        )
        for flow in flows:
            if flow.project_id in score_map:
                continue
            score_map[flow.project_id] = float(flow.final_score) if flow.final_score is not None else None

    class_ids = list({w.class_id for w in works if w.class_id})
    classes = db.query(EduClass).filter(EduClass.id.in_(class_ids)).all() if class_ids else []
    class_map = {c.id: c for c in classes}
    teacher_ids = list({c.teacher_id for c in classes if c.teacher_id})
    teachers = db.query(SysUser).filter(SysUser.id.in_(teacher_ids)).all() if teacher_ids else []
    teacher_map = {t.id: t for t in teachers}

    result = []
    for work in works:
        edu_class = class_map.get(work.class_id)
        teacher = teacher_map.get(edu_class.teacher_id) if edu_class and edu_class.teacher_id else None
        teacher_name = teacher.real_name if teacher else None

        uploader = db.query(SysUser).get(work.uploader_id) if work.uploader_id else None
        uploader_name = uploader.real_name if uploader else None

        team_name = None
        if work.team_id:
            team = db.query(EduTeam).get(work.team_id)
            team_name = team.name if team else None

        if work.work_type == "INDIVIDUAL" and work.team_members:
            team_members_text = str(work.team_members).strip()
            if team_members_text:
                uploader_name = team_members_text
        if uploader_name == teacher_name and work.team_members:
            team_members_text = str(work.team_members).strip()
            if team_members_text:
                uploader_name = team_members_text

        # 将 COS URL 转换为预签名 URL
        def to_signed_url(url):
            if not url or not url.startswith('http'):
                return url
            if not cos_uploader.enabled:
                return url
            try:
                # 提取 COS key（保留URL编码）
                if 'cos.' in url:
                    # URL格式: https://bucket.cos.region/mykey
                    # key已经包含URL编码的中文
                    key = url.split('.cos.')[1].split('/', 1)[1] if '/' in url.split('.cos.')[1] else ''
                    if key:
                        success, signed, err = get_presigned_url(key)
                        if success:
                            # 返回预签名URL，文件名部分保持URL编码（这是正常的）
                            return signed
            except Exception:
                pass
            return url
        
        result.append(WorkArchiveResponse(
            id=work.id,
            title=work.title,
            work_type=work.work_type,
            is_archived=bool(work.is_archived),
            archive_time=work.archive_time,
            archive_semester=work.archive_semester,
            uploader_name=uploader_name,
            team_name=team_name,
            team_members=work.team_members,
            teacher_name=work.teacher_name or teacher_name,
            ppt_url=to_signed_url(work.ppt_url),
            doc_url=to_signed_url(work.doc_url),
            video_url=to_signed_url(work.video_url),
            code_url=to_signed_url(work.code_url),
            other_files=work.other_files,
            judge1_name=work.judge1_name,
            judge1_score=float(work.judge1_score) if work.judge1_score is not None else None,
            judge2_name=work.judge2_name,
            judge2_score=float(work.judge2_score) if work.judge2_score is not None else None,
            final_score=float(work.final_score) if work.final_score is not None else (score_map.get(work.id) if score_map.get(work.id) else None)
        ))

    return result


def _require_work_permission(work: ResProjectWork, db: Session, current_user: SysUser) -> None:
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")
    cls = db.query(EduClass).filter(EduClass.id == work.class_id).first()
    if not cls:
        raise HTTPException(status_code=404, detail="班级不存在")
    if current_user.role != "ADMIN" and cls.teacher_id != current_user.id:
        raise HTTPException(status_code=404, detail="作品不存在或无权限")


def _work_to_detail(work: ResProjectWork, db: Session) -> WorkDetailResponse:
    # 将 COS URL 转换为预签名 URL
    def to_signed_url(url):
        if not url or not url.startswith('http'):
            return url
        if not cos_uploader.enabled:
            return url
        try:
            if 'cos.' in url:
                key = url.split('.cos.')[1].split('/', 1)[1] if '/' in url.split('.cos.')[1] else ''
                if key:
                    success, signed, err = get_presigned_url(key)
                    if success:
                        return signed
        except Exception:
            pass
        return url
    
    uploader = db.query(SysUser).get(work.uploader_id) if work.uploader_id else None
    team_name = None
    if work.team_id:
        team = db.query(EduTeam).get(work.team_id)
        team_name = team.name if team else None
    return WorkDetailResponse(
        id=work.id,
        class_id=work.class_id,
        title=work.title,
        work_type=work.work_type,
        is_archived=bool(work.is_archived),
        archive_time=work.archive_time,
        archive_semester=work.archive_semester,
        uploader_id=work.uploader_id,
        uploader_name=uploader.real_name if uploader else None,
        team_id=work.team_id,
        team_name=team_name,
        team_members=work.team_members,
        teacher_name=work.teacher_name,
        description=work.description,
        file_url=to_signed_url(work.file_url),
        ppt_url=to_signed_url(work.ppt_url),
        doc_url=to_signed_url(work.doc_url),
        video_url=to_signed_url(work.video_url),
        code_url=to_signed_url(work.code_url),
        image_urls=work.image_urls,
        other_files=work.other_files,
        created_at=work.created_at,
        upload_mode=getattr(work, "upload_mode", None),
        audit_status=getattr(work, "audit_status", None),
        is_downloadable=getattr(work, "is_downloadable", None),
        judge1_name=work.judge1_name,
        judge1_score=float(work.judge1_score) if work.judge1_score is not None else None,
        judge2_name=work.judge2_name,
        judge2_score=float(work.judge2_score) if work.judge2_score is not None else None,
        final_score=float(work.final_score) if work.final_score is not None else None,
    )


@router.get("/works/{work_id}", response_model=WorkDetailResponse)
def get_work_detail(
    work_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    work = db.query(ResProjectWork).filter(ResProjectWork.id == work_id).first()
    if not work:
        raise HTTPException(status_code=404, detail="作品不存在")
    _require_work_permission(work, db, current_user)
    return _work_to_detail(work, db)


@router.post("/works", response_model=WorkDetailResponse)
def create_work(
    payload: WorkCreateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="无权限")

    class_query = db.query(EduClass).filter(EduClass.id == payload.class_id)
    if current_user.role != "ADMIN":
        class_query = class_query.filter(EduClass.teacher_id == current_user.id)
    edu_class = class_query.first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在或无权限")

    title = (payload.title or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="作品标题不能为空")

    is_sqlite = (getattr(db.bind, "dialect", None) and db.bind.dialect.name == "sqlite")
    work = ResProjectWork(
        class_id=payload.class_id,
        uploader_id=current_user.id,
        title=title,
        work_type=payload.work_type or "INDIVIDUAL",
        is_archived=bool(payload.is_archived),
        archive_time=datetime.now() if payload.is_archived else None,
        archive_semester=(payload.archive_semester or "").strip() or None,
        team_id=payload.team_id,
        team_members=(payload.team_members or "").strip() or None,
        description=(payload.description or "").strip() or None,
        audit_status="APPROVED",
        upload_mode="TEACHER"
    )
    if is_sqlite:
        last_id_row = db.query(ResProjectWork.id).order_by(ResProjectWork.id.desc()).first()
        work.id = int((last_id_row[0] if last_id_row else 0) + 1)

    db.add(work)
    db.commit()
    db.refresh(work)
    return _work_to_detail(work, db)


@router.put("/works/{work_id}", response_model=WorkDetailResponse)
def update_work(
    work_id: int,
    payload: WorkUpdateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    work = db.query(ResProjectWork).filter(ResProjectWork.id == work_id).first()
    if not work:
        raise HTTPException(status_code=404, detail="作品不存在")
    _require_work_permission(work, db, current_user)

    data = payload.dict(exclude_unset=True)
    for k in ["title", "work_type", "archive_semester", "team_members", "teacher_name", "description", "file_url", "ppt_url", "doc_url", "video_url", "code_url", "judge1_name", "judge2_name"]:
        if k in data:
            v = data.get(k)
            if isinstance(v, str) and not v.strip():
                v = None
            setattr(work, k, v)

    if "team_id" in data:
        work.team_id = data["team_id"]

    if "is_archived" in data:
        work.is_archived = bool(data["is_archived"])
        if work.is_archived and not work.archive_time:
            work.archive_time = datetime.now()
        if not work.is_archived:
            work.archive_time = None

    if "image_urls" in data:
        images = data["image_urls"] or []
        work.image_urls = ",".join([str(x).strip() for x in images if str(x).strip()]) if images else None

    if "other_files" in data:
        others = data["other_files"] or []
        normalized: List[Union[str, dict]] = []
        for x in others:
            if isinstance(x, dict):
                path_value = str(x.get("path") or "").strip()
                if not path_value:
                    continue
                title_value = str(x.get("title") or "").strip()
                desc_value = str(x.get("description") or "").strip()
                normalized.append({
                    "path": path_value,
                    "title": title_value,
                    "description": desc_value
                })
            else:
                s = str(x).strip()
                if s:
                    normalized.append(s)
        work.other_files = json.dumps(normalized, ensure_ascii=False) if normalized else None

    if "judge1_score" in data:
        work.judge1_score = data["judge1_score"]
    if "judge2_score" in data:
        work.judge2_score = data["judge2_score"]
    if "final_score" in data:
        work.final_score = data["final_score"]
    elif "judge1_score" in data or "judge2_score" in data:
        scores = [work.judge1_score, work.judge2_score]
        scores = [float(s) for s in scores if s is not None]
        work.final_score = sum(scores) / len(scores) if scores else None

    db.commit()
    db.refresh(work)
    return _work_to_detail(work, db)


def _save_archive_upload(upload_file: UploadFile, class_id: int, archive_semester: str, prefix: str, work_id: int = None, db: Session = None) -> Optional[str]:
    if not upload_file:
        return None

    # 验证文件扩展名
    if not validate_file_extension(upload_file.filename):
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: {upload_file.filename}")

    # 获取原始文件名（不含扩展名）
    original_name = upload_file.filename if upload_file.filename else ""
    original_name_stem = Path(original_name).stem
    ext = Path(original_name).suffix if upload_file.filename else ""

    semester_dir = WORKS_DIR / "archives" / f"class_{class_id}" / re.sub(r"[\/:*?\"<>|]+", "_", str(archive_semester or "unknown").strip())
    semester_dir.mkdir(parents=True, exist_ok=True)

    # 如果提供了 work_id，检测是否已有同名文件需要覆盖
    should_overwrite = False
    existing_url = None
    if work_id and db:
        from backend.app.models.models import ResProjectWork
        work = db.query(ResProjectWork).filter(ResProjectWork.id == work_id).first()
        if work:
            # 检查对应类型的URL
            if prefix == 'ppt':
                existing_url = work.ppt_url
            elif prefix == 'doc':
                existing_url = work.doc_url
            elif prefix == 'video':
                existing_url = work.video_url
            elif prefix == 'code':
                existing_url = work.code_url

            # 如果已有文件，比较文件名
            if existing_url:
                existing_name = Path(existing_url).stem
                # 检查是否包含原始文件名（去掉UUID前缀后比较）
                # 现有文件格式: UUID_prefix_name.ext, 需要去掉UUID_prefix部分
                if '_' in existing_name:
                    parts = existing_name.split('_', 1)
                    if len(parts) > 1:
                        existing_name_without_prefix = parts[1]
                    else:
                        existing_name_without_prefix = existing_name
                else:
                    existing_name_without_prefix = existing_name

                # 比较原始文件名和现有文件名
                if original_name_stem == existing_name_without_prefix:
                    should_overwrite = True
                    # 删除COS上旧文件（如果COS启用）
                    if cos_uploader.enabled:
                        cos_key = str(Path(existing_url).name)
                        cos_uploader.delete_file(cos_key)
                    # 删除本地旧文件
                    try:
                        Path(existing_url).unlink(missing_ok=True)
                    except Exception:
                        pass

    # 生成文件名
    if should_overwrite and existing_url:
        # 使用与原文件相同的命名方式（保留原文件名）
        dst = semester_dir / f"{original_name_stem}_{prefix}{ext}"
    else:
        # 使用UUID生成唯一文件名
        dst = semester_dir / f"{uuid.uuid4().hex[:8]}_{prefix}{ext}"

    content = upload_file.file.read()
    dst.write_bytes(content)
    return str(dst)

@router.post("/works/{work_id}/upload", response_model=WorkDetailResponse)
def upload_work_materials(
    work_id: int,
    doc_file: UploadFile = File(None),
    ppt_file: UploadFile = File(None),
    video_file: UploadFile = File(None),
    code_file: UploadFile = File(None),
    other_files: List[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    work = db.query(ResProjectWork).filter(ResProjectWork.id == work_id).first()
    if not work:
        raise HTTPException(status_code=404, detail="作品不存在")
    _require_work_permission(work, db, current_user)

    archive_semester = work.archive_semester or "unknown"

    if doc_file:
        saved = _save_archive_upload(doc_file, work.class_id, archive_semester, "doc", work.id, db)
        if saved:
            # Overwrite the doc_url when uploading same type file (new version)
            work.doc_url = saved
    if ppt_file:
        saved = _save_archive_upload(ppt_file, work.class_id, archive_semester, "ppt", work.id, db)
        if saved:
            # Overwrite the ppt_url when uploading same type file (new version)
            work.ppt_url = saved
    if video_file:
        saved = _save_archive_upload(video_file, work.class_id, archive_semester, "video", work.id, db)
        if saved:
            work.video_url = saved
    if code_file:
        saved = _save_archive_upload(code_file, work.class_id, archive_semester, "code", work.id, db)
        if saved:
            work.code_url = saved

    if other_files:
        try:
            current = json.loads(work.other_files) if work.other_files else []
            if not isinstance(current, list):
                current = []
        except Exception:
            current = []
        normalized_current: List[dict] = []
        for x in current:
            if isinstance(x, dict):
                path_value = str(x.get("path") or "").strip()
                if not path_value:
                    continue
                normalized_current.append({
                    "path": path_value,
                    "title": str(x.get("title") or "").strip(),
                    "description": str(x.get("description") or "").strip()
                })
            else:
                s = str(x).strip()
                if s:
                    normalized_current.append({"path": s, "title": "", "description": ""})
        for f in other_files:
            saved = _save_archive_upload(f, work.class_id, archive_semester, "other", work.id, db)
            if saved:
                normalized_current.append({
                    "path": saved,
                    "title": "",
                    "description": str(f.filename or "").strip()
                })
        work.other_files = json.dumps(normalized_current, ensure_ascii=False) if normalized_current else None

    db.commit()
    db.refresh(work)
    return _work_to_detail(work, db)


@router.delete("/works/{work_id}")
def delete_work(
    work_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    work = db.query(ResProjectWork).filter(ResProjectWork.id == work_id).first()
    if not work:
        raise HTTPException(status_code=404, detail="作品不存在")
    _require_work_permission(work, db, current_user)
    db.delete(work)
    db.commit()
    return {"message": "删除成功"}


@router.api_route("/works/batch-update", methods=["POST", "PUT"])
def batch_update_works(
    payload: WorkBatchUpdateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    ids = list({int(x) for x in (payload.ids or []) if str(x).isdigit()})
    if not ids:
        raise HTTPException(status_code=400, detail="请选择要操作的作品")

    works = db.query(ResProjectWork).filter(ResProjectWork.id.in_(ids)).all()
    if not works:
        raise HTTPException(status_code=404, detail="作品不存在")

    archive_semester = (payload.archive_semester or "").strip() if payload.archive_semester is not None else None
    updated = 0
    now = datetime.now()

    for work in works:
        _require_work_permission(work, db, current_user)
        if payload.is_archived is not None:
            work.is_archived = bool(payload.is_archived)
            if work.is_archived:
                if not work.archive_time:
                    work.archive_time = now
            else:
                work.archive_time = None
        if archive_semester is not None:
            work.archive_semester = archive_semester or None
        updated += 1

    db.commit()
    return {"message": f"批量更新成功：{updated}条", "updated": updated}


@router.api_route("/works/batch-delete", methods=["POST", "DELETE"])
def batch_delete_works(
    payload: WorkBatchDeleteRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    ids = list({int(x) for x in (payload.ids or []) if str(x).isdigit()})
    if not ids:
        raise HTTPException(status_code=400, detail="请选择要删除的作品")

    works = db.query(ResProjectWork).filter(ResProjectWork.id.in_(ids)).all()
    if not works:
        raise HTTPException(status_code=404, detail="作品不存在")

    deleted = 0
    for work in works:
        _require_work_permission(work, db, current_user)
        db.delete(work)
        deleted += 1

    db.commit()
    return {"message": f"批量删除成功：{deleted}条", "deleted": deleted}


@router.get("/download-package")
def download_archive_package(
    class_id: int,
    work_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """打包下载归档材料"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="只有教师可以下载")

    # 验证班级属于该教师
    edu_class = db.query(EduClass).filter(
        EduClass.id == class_id,
        EduClass.teacher_id == current_user.id
    ).first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在或无权限")

    # 获取已归档的作品
    query = db.query(ResProjectWork).filter(
        ResProjectWork.class_id == class_id,
        ResProjectWork.is_archived == True
    )
    if work_type:
        query = query.filter(ResProjectWork.work_type == work_type)

    works = query.all()
    if not works:
        raise HTTPException(status_code=404, detail="没有找到已归档的作品")

    # 创建临时zip文件
    temp_dir = BASE_DIR / "backend" / "uploads" / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    zip_filename = f"archive_{class_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.zip"
    zip_path = temp_dir / zip_filename

    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for work in works:
            # 获取作者/团队信息用于命名文件夹
            uploader = db.query(SysUser).get(work.uploader_id) if work.uploader_id else None
            uploader_name = uploader.real_name if uploader else "未知"
            team_name = ""
            if work.team_id:
                team = db.query(EduTeam).get(work.team_id)
                team_name = f"_{team.name}" if team else ""

            folder_name = f"{work.title}_{uploader_name}{team_name}"

            # 收集需要添加的文件
            files_to_add = []
            if work.ppt_url:
                files_to_add.append(("ppt_url", work.ppt_url))
            if work.doc_url:
                files_to_add.append(("doc_url", work.doc_url))
            if work.file_url:
                files_to_add.append(("file_url", work.file_url))
            if work.video_url:
                files_to_add.append(("video_url", work.video_url))
            if work.code_url:
                files_to_add.append(("code_url", work.code_url))
            if work.image_urls:
                images = work.image_urls.split(",")
                for i, img in enumerate(images):
                    files_to_add.append((f"image_{i+1}", img.strip()))
            if work.other_files:
                try:
                    extra_files = json.loads(work.other_files)
                    if isinstance(extra_files, list):
                        for i, f in enumerate(extra_files):
                            if not f:
                                continue
                            if isinstance(f, dict):
                                p = str(f.get("path") or "").strip()
                                if p:
                                    files_to_add.append((f"other_{i+1}", p))
                            else:
                                p = str(f).strip()
                                if p:
                                    files_to_add.append((f"other_{i+1}", p))
                except Exception:
                    pass

            # 添加文件到zip
            for field_name, file_url in files_to_add:
                if file_url:
                    file_path = Path(file_url)
                    if not file_path.is_absolute():
                        file_path = WORKS_DIR / file_url
                    if file_path.exists():
                        ext = file_path.suffix
                        arcname = f"{folder_name}/{field_name}{ext}"
                        zipf.write(file_path, arcname)

    # 返回文件
    return FileResponse(
        path=zip_path,
        filename=zip_filename,
        media_type="application/zip"
    )


@router.get("/file")
def serve_archive_file(path: str = Query(...)):
    raw = str(path or "")
    if raw.lower().startswith("http://") or raw.lower().startswith("https://"):
        return RedirectResponse(url=raw)
    file_path = _resolve_archive_file(path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    media_type = mimetypes.guess_type(file_path.name)[0]
    ascii_name = re.sub(r'[^A-Za-z0-9._-]', '_', file_path.name)
    if not ascii_name:
        ascii_name = "download"
    quoted_name = quote(file_path.name)
    disposition = f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{quoted_name}'
    if file_path.suffix.lower() in [".mp4", ".webm", ".ogg", ".mov"]:
        return FileResponse(
            file_path,
            media_type=media_type or "video/mp4",
            headers={"Accept-Ranges": "bytes"}
        )

    return FileResponse(
        file_path,
        media_type=media_type or "application/octet-stream",
        headers={"Content-Disposition": disposition}
    )


@router.get("/public-url")
def get_public_url(path: str = Query(...)):
    # 首先尝试使用预签名URL
    if cos_uploader.enabled:
        try:
            cos_key = path.lstrip('/')
            success, url, err = get_presigned_url(cos_key)
            if success:
                return {"url": url}
        except Exception:
            pass
    
    # 如果不是COS路径或预签名失败，返回原始路径
    return {"url": path}


@router.get("/preview")
def preview_archive_file(
    path: str = Query(...),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    raw = str(path or "")
    if raw.lower().startswith("http://") or raw.lower().startswith("https://"):
        return RedirectResponse(url=raw)
    file_path = _resolve_archive_file(path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    suffix = file_path.suffix.lower()
    if suffix in [".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx"]:
        pdf_path, tmp_dir = _convert_office_to_pdf(file_path)
        background_tasks.add_task(shutil.rmtree, tmp_dir, ignore_errors=True)
        return FileResponse(
            pdf_path,
            media_type="application/pdf",
            headers={"Content-Disposition": _build_content_disposition(pdf_path.name, "inline")}
        )

    media_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    return FileResponse(
        file_path,
        media_type=media_type,
        headers={"Content-Disposition": _build_content_disposition(file_path.name, "inline")}
    )


@router.post("/import-excel")
async def import_from_excel(
    background_tasks: BackgroundTasks,
    class_id: int = Form(...),
    archive_semester: str = Form(...),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
    file: UploadFile = File(...),
    materials_zip: UploadFile = File(None)
):
    """从Excel导入历史材料"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="只有教师可以导入")

    # 验证班级存在且属于该教师（管理员可操作所有班级）
    class_query = db.query(EduClass).filter(EduClass.id == class_id)
    if current_user.role != "ADMIN":
        class_query = class_query.filter(EduClass.teacher_id == current_user.id)
    edu_class = class_query.first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在或无权限")

    # 保存上传的文件
    temp_dir = BASE_DIR / "backend" / "uploads" / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    file_path = temp_dir / f"{uuid.uuid4()}.xlsx"
    zip_path = temp_dir / f"{uuid.uuid4()}.zip"
    extracted_dir = temp_dir / f"extract_{uuid.uuid4().hex}"

    with file_path.open("wb") as buffer:
        content = await file.read()
        buffer.write(content)

    file_index = {}
    if materials_zip:
        with zip_path.open("wb") as buffer:
            content = await materials_zip.read()
            buffer.write(content)

        extracted_dir.mkdir(parents=True, exist_ok=True)
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    name = _fix_zip_filename(info.filename or "", info)
                    name = name.replace("\\", "/")
                    if not name or name.startswith("/") or name.startswith("\\"):
                        continue
                    if any(part in ("..", "") for part in name.split("/")):
                        continue
                    target = extracted_dir / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info, "r") as src, target.open("wb") as dst:
                        shutil.copyfileobj(src, dst)

            for p in extracted_dir.rglob("*"):
                if p.is_file():
                    key = p.name.strip().lower()
                    if key:
                        file_index.setdefault(key, []).append(p)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"无法解压Zip材料包: {str(e)}")
        finally:
            try:
                zip_path.unlink(missing_ok=True)
            except Exception:
                background_tasks.add_task(lambda p: Path(p).unlink(missing_ok=True), str(zip_path))
            background_tasks.add_task(shutil.rmtree, extracted_dir, ignore_errors=True)

    # 使用pandas读取Excel
    try:
        import pandas as pd
        sheets = []
        with pd.ExcelFile(file_path) as xls:
            for sheet_name in xls.sheet_names:
                sheets.append((sheet_name, pd.read_excel(xls, sheet_name=sheet_name)))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"无法读取Excel文件: {str(e)}")
    finally:
        try:
            file_path.unlink(missing_ok=True)
        except PermissionError:
            background_tasks.add_task(lambda p: Path(p).unlink(missing_ok=True), str(file_path))

    # 处理导入数据
    imported_count = 0
    skipped_count = 0
    errors = []
    seen_keys = set()
    is_sqlite = getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"
    user_id_counter = None
    class_student_id_counter = None
    team_id_counter = None
    team_member_id_counter = None
    work_id_counter = None
    if is_sqlite:
        try:
            user_id_counter = int((db.query(func.max(SysUser.id)).scalar() or 0)) + 1
        except Exception:
            user_id_counter = 1
        try:
            class_student_id_counter = int((db.query(func.max(EduClassStudent.id)).scalar() or 0)) + 1
        except Exception:
            class_student_id_counter = 1
        try:
            team_id_counter = int((db.query(func.max(EduTeam.id)).scalar() or 0)) + 1
        except Exception:
            team_id_counter = 1
        try:
            team_member_id_counter = int((db.query(func.max(EduTeamMember.id)).scalar() or 0)) + 1
        except Exception:
            team_member_id_counter = 1
        try:
            work_id_counter = int((db.query(func.max(ResProjectWork.id)).scalar() or 0)) + 1
        except Exception:
            work_id_counter = 1

    def normalize_key(value):
        s = str(value).strip().lower()
        s = s.replace("\u3000", "").replace(" ", "").replace("\n", "").replace("\r", "")
        s = re.sub(r"[()（）\[\]【】{}<>《》,，。．·:：;；/\\\-—_]+", "", s)
        return s

    def normalize_person_name(value) -> str:
        if is_missing(value):
            return ""
        s = str(value)
        s = s.replace("\ufeff", "").replace("\u200b", "").replace("\xa0", " ")
        s = re.sub(r"\s+", "", s).strip()
        return s

    def normalize_student_no(value) -> str:
        if is_missing(value):
            return ""
        try:
            import numpy as np

            if isinstance(value, (np.integer, int)):
                return str(int(value))
            if isinstance(value, (np.floating, float)):
                fv = float(value)
                if fv.is_integer():
                    return str(int(fv))
        except Exception:
            pass

        s = str(value).strip()
        s = s.replace("\u3000", "").replace(" ", "").replace("\xa0", "")
        if re.fullmatch(r"\d+\.0+", s):
            return s.split(".", 1)[0]
        try:
            from decimal import Decimal

            if re.fullmatch(r"[+-]?\d+(\.\d+)?([eE][+-]?\d+)?", s):
                d = Decimal(s)
                if d == d.to_integral_value():
                    return str(int(d))
        except Exception:
            pass
        return s

    def is_missing(value):
        if value is None:
            return True
        try:
            if pd.isna(value):
                return True
        except Exception:
            pass
        if isinstance(value, str) and not value.strip():
            return True
        return False

    def pick(row, col_map, keys):
        for key in keys:
            raw = str(key)
            if raw in row:
                value = row.get(raw)
                if not is_missing(value):
                    return value
            norm = normalize_key(key)
            if norm in col_map:
                value = row.get(col_map[norm])
                if not is_missing(value):
                    return value
            if norm:
                for ck in col_map:
                    if norm in ck:
                        value = row.get(col_map[ck])
                        if not is_missing(value):
                            return value
        return None

    def split_files(value):
        if is_missing(value):
            return []
        import re
        parts = re.split(r"[,\n，;；]+", str(value))
        return [p.strip() for p in parts if p and str(p).strip()]

    def split_names(value):
        if is_missing(value):
            return []
        parts = re.split(r"[,\n，;；、/]+", str(value))
        return [normalize_person_name(p) for p in parts if p and normalize_person_name(p)]

    def split_ids(value):
        if is_missing(value):
            return []
        parts = re.split(r"[,\n，;；、/]+", str(value))
        return [normalize_student_no(p) for p in parts if p and normalize_student_no(p)]

    def assign_files(files):
        ppt_url = None
        doc_url = None
        video_url = None
        code_url = None
        image_urls = []
        other_files = []

        for f in files:
            lower = f.lower()
            if lower.endswith((".ppt", ".pptx")):
                # Fixed: handle multiple PPT files - first one as ppt_url, rest to other_files with title
                if not ppt_url:
                    ppt_url = f
                else:
                    # Add as object with title for display
                    fname = Path(f).name if f else ''
                    other_files.append({'path': f, 'title': fname, 'description': fname})
                continue
            if lower.endswith((".doc", ".docx")):
                # Fixed: handle multiple DOC files - first one as doc_url, rest to other_files with title
                if not doc_url:
                    doc_url = f
                else:
                    # Add as object with title for display
                    fname = Path(f).name if f else ''
                    other_files.append({'path': f, 'title': fname, 'description': fname})
                continue
            if lower.endswith((".mp4", ".mov", ".avi", ".mkv", ".wmv")):
                video_url = video_url or f
                continue
            if lower.endswith((".zip", ".rar", ".7z")):
                code_url = code_url or f
                continue
            if lower.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp")):
                image_urls.append(f)
                continue
            other_files.append(f)

        return ppt_url, doc_url, video_url, code_url, image_urls, other_files

    def safe_segment(value: str) -> str:
        s = str(value or "").strip()
        s = re.sub(r"[\\\\/:*?\"<>|]+", "_", s)
        s = re.sub(r"\s+", " ", s).strip()
        return s[:80] or "unknown"

    def persist_file(original: str) -> Optional[str]:
        if not original:
            return None
        key = Path(str(original)).name.strip().lower()
        candidates = file_index.get(key) if key else None
        if not candidates:
            return None
        src = candidates.pop(0)
        if not candidates:
            file_index.pop(key, None)

        semester_dir = WORKS_DIR / "archives" / f"class_{class_id}" / safe_segment(archive_semester)
        semester_dir.mkdir(parents=True, exist_ok=True)
        dst = semester_dir / f"{uuid.uuid4().hex[:8]}_{src.name}"
        shutil.copy2(src, dst)
        if cos_uploader.enabled:
            cos_key = str(dst.relative_to(WORKS_DIR)).replace("\\", "/")
            success, url, err = upload_to_cos(str(dst), cos_key)
            try:
                dst.unlink(missing_ok=True)
            except Exception:
                pass
            if not success:
                raise HTTPException(status_code=400, detail=err or "COS上传失败")
            return url
        return str(dst)

    missing_files = []

    roster_no_to_name = {}
    roster_name_to_no = {}
    for sheet_name, df in sheets:
        if df is None or df.empty:
            continue
        try:
            sheet_hint = normalize_key(sheet_name)
            col_map = {normalize_key(c): c for c in df.columns}
            cols = set(col_map.keys())

            if "学生信息" in sheet_hint or ("文本" in cols and any(k in cols for k in ("字段1", "字段_1", "字段 1"))):
                first_col = df.columns[0] if len(df.columns) >= 1 else None
                second_col = df.columns[1] if len(df.columns) >= 2 else None
                if first_col is not None and second_col is not None:
                    for _, r in df.iterrows():
                        no_val = r.get(first_col)
                        name_val = r.get(second_col)
                        no = normalize_student_no(no_val)
                        name = normalize_person_name(name_val)
                        if not no:
                            continue
                        if name:
                            roster_no_to_name.setdefault(no, name)
                            roster_name_to_no.setdefault(name, no)
                continue

            has_no = any(k in cols for k in (normalize_key("学号"), normalize_key("学生学号"), normalize_key("student_no")))
            has_name = any(k in cols for k in (normalize_key("姓名"), normalize_key("学生姓名"), normalize_key("real_name")))
            if has_no and has_name:
                for _, r in df.iterrows():
                    no_val = pick(r, col_map, ["学号", "学生学号", "student_no", "student_id", "学生编号", "编号"])
                    name_val = pick(r, col_map, ["姓名", "学生姓名", "real_name", "学生"])
                    no = normalize_student_no(no_val)
                    name = normalize_person_name(name_val)
                    if not no:
                        continue
                    if name:
                        roster_no_to_name.setdefault(no, name)
                        roster_name_to_no.setdefault(name, no)
        except Exception:
            continue

    created_students = 0
    created_enrollments = 0
    if roster_no_to_name:
        for no, name in roster_no_to_name.items():
            user = db.query(SysUser).filter(SysUser.username == no).first()
            if not user:
                user = SysUser(username=no, password_hash=pwd_context.hash("123456"), real_name=name or no, role="STUDENT")
                if is_sqlite:
                    user.id = int(user_id_counter)
                    user_id_counter += 1
                db.add(user)
                db.flush()
                created_students += 1
            else:
                if name and user.role == "STUDENT" and (user.real_name or "").strip() != name:
                    user.real_name = name
            exists = db.query(EduClassStudent).filter(EduClassStudent.class_id == class_id, EduClassStudent.student_id == user.id).first()
            if not exists:
                enrollment = EduClassStudent(class_id=class_id, student_id=user.id)
                if is_sqlite:
                    enrollment.id = int(class_student_id_counter)
                    class_student_id_counter += 1
                db.add(enrollment)
                created_enrollments += 1
        db.commit()

    for sheet_name, df in sheets:
        if df is None or df.empty:
            continue

        col_map = {normalize_key(c): c for c in df.columns}
        sheet_hint = normalize_key(sheet_name)
        sheet_cols = set(col_map.keys())
        sheet_markers = {
            normalize_key("作品标题"),
            normalize_key("标题"),
            normalize_key("title"),
            normalize_key("主题"),
            normalize_key("报告主题"),
            normalize_key("WORD附件"),
            normalize_key("PPT附件"),
            normalize_key("其他附件"),
            normalize_key("作品链接"),
            normalize_key("链接"),
            normalize_key("URL"),
            normalize_key("网址"),
            normalize_key("学号"),
            normalize_key("姓名"),
            normalize_key("团队名称"),
            normalize_key("班组"),
            normalize_key("组员"),
            normalize_key("成员"),
        }
        has_marker = not sheet_cols.isdisjoint(sheet_markers)
        if not has_marker:
            for col in sheet_cols:
                if any(marker and marker in col for marker in sheet_markers):
                    has_marker = True
                    break
        if not has_marker:
            continue
        has_member_columns = any(("组员" in c or "成员" in c or "队员" in c) for c in sheet_cols)
        has_leader_columns = any(("组长" in c or "队长" in c) for c in sheet_cols)
        default_work_type = "TEAM" if "团队" in sheet_hint else ("INDIVIDUAL" if "个人" in sheet_hint else None)

        for idx, row in df.iterrows():
            try:
                if hasattr(row, "isna") and row.isna().all():
                    continue

                title_value = pick(row, col_map, ["作品标题", "标题", "title", "主题", "报告主题"])
                title = "" if is_missing(title_value) else str(title_value).strip()

                leader_name_value = pick(row, col_map, ["学生姓名", "作者", "student", "姓名", "组长姓名", "组长", "队长", "队长姓名", "负责人"])
                leader_name = normalize_person_name(leader_name_value)

                student_no_value = pick(row, col_map, ["学号", "学生学号", "student_no", "student_id", "学生编号", "编号", "组长学号", "队长学号"])
                student_no = normalize_student_no(student_no_value)
                if not student_no and leader_name and leader_name in roster_name_to_no:
                    student_no = normalize_student_no(roster_name_to_no.get(leader_name) or "")

                team_name_value = pick(row, col_map, ["团队名称", "小组", "team", "班组", "组名", "队伍", "团队", "小组名称", "组别"])
                team_name = "" if is_missing(team_name_value) else str(team_name_value).strip()

                work_type_str_value = pick(row, col_map, ["作品类型", "work_type", "类型"])
                work_type_str = "" if is_missing(work_type_str_value) else str(work_type_str_value).strip()

                work_type = default_work_type
                if not work_type:
                    if work_type_str and ("团队" in work_type_str or "team" in work_type_str.lower()):
                        work_type = "TEAM"
                    else:
                        likely_person_team_name = False
                        if team_name:
                            team_name_key = team_name.strip()
                            if team_name_key and roster_name_to_no and team_name_key in roster_name_to_no:
                                likely_person_team_name = True
                            if leader_name and team_name_key and team_name_key == str(leader_name).strip():
                                likely_person_team_name = True
                        work_type = "TEAM" if ((team_name and not likely_person_team_name) or has_member_columns or has_leader_columns) else "INDIVIDUAL"

                if not title:
                    fallback_title_value = pick(row, col_map, ["WORD附件", "PPT附件", "其他附件"])
                    if not is_missing(fallback_title_value):
                        title = str(fallback_title_value).split(",")[0].strip()

                description_value = pick(row, col_map, ["描述", "description", "说明"])
                description = "" if is_missing(description_value) else str(description_value).strip()

                if not title:
                    errors.append(f"{sheet_name} 第{idx+1}行：缺少作品标题")
                    continue

                dedup_key = (work_type, title, team_name or leader_name or student_no)

                word_files = split_files(pick(row, col_map, ["WORD附件", "word", "doc"]))
                ppt_files = split_files(pick(row, col_map, ["PPT附件", "ppt"]))
                other_files_value = split_files(pick(row, col_map, ["其他附件", "附件", "files"]))
                all_files = [*word_files, *ppt_files, *other_files_value]
                ppt_url, doc_url, video_url, code_url, image_urls, other_files = assign_files(all_files)
                ppt_url = None
                doc_url = None
                video_url = None
                code_url = None
                image_urls = []
                other_files = []

                # 提取评委分数（个人作品）
                judge1_name = None
                judge1_score = None
                judge2_name = None
                judge2_score = None
                # 查找所有评分列（以评分结尾的列）
                for col_name in df.columns:
                    col_normalized = normalize_key(col_name)
                    if '评分' in col_name or 'score' in col_normalized:
                        score_val = row.get(col_name)
                        if not is_missing(score_val):
                            try:
                                score_num = float(score_val)
                                if judge1_score is None:
                                    # 第一位评委
                                    judge1_name = col_name.replace('评分', '').strip()
                                    judge1_score = score_num
                                elif judge2_score is None:
                                    # 第二位评委
                                    judge2_name = col_name.replace('评分', '').strip()
                                    judge2_score = score_num
                            except (ValueError, TypeError):
                                pass

                if file_index:
                    if ppt_url and not Path(str(ppt_url)).exists():
                        persisted = persist_file(str(ppt_url))
                        if persisted:
                            ppt_url = persisted
                        else:
                            missing_files.append(str(ppt_url))
                    if doc_url and not Path(str(doc_url)).exists():
                        persisted = persist_file(str(doc_url))
                        if persisted:
                            doc_url = persisted
                        else:
                            missing_files.append(str(doc_url))
                    if video_url and not Path(str(video_url)).exists():
                        persisted = persist_file(str(video_url))
                        if persisted:
                            video_url = persisted
                        else:
                            missing_files.append(str(video_url))
                    if code_url and not Path(str(code_url)).exists():
                        persisted = persist_file(str(code_url))
                        if persisted:
                            code_url = persisted
                        else:
                            missing_files.append(str(code_url))
                    if image_urls:
                        persisted_images = []
                        for img in image_urls:
                            persisted = persist_file(str(img))
                            if persisted:
                                persisted_images.append(persisted)
                            else:
                                missing_files.append(str(img))
                        image_urls = persisted_images
                    if other_files:
                        persisted_other = []
                        for f in other_files:
                            persisted = persist_file(str(f))
                            if persisted:
                                persisted_other.append(persisted)
                            else:
                                missing_files.append(str(f))
                        other_files = persisted_other

                member_names = []
                member_ids = []
                if leader_name:
                    member_names.append(leader_name)
                for c in df.columns:
                    cn = normalize_key(c)
                    if "组员" in cn or "成员" in cn or "队员" in cn:
                        v = row.get(c)
                        if not is_missing(v):
                            if "学号" in cn or "编号" in cn or cn.endswith("id"):
                                member_ids.extend(split_ids(v))
                            else:
                                member_names.extend(split_names(v))
                member_names = [n for n in dict.fromkeys(member_names) if n]
                if roster_name_to_no:
                    for n in member_names:
                        no = roster_name_to_no.get(n)
                        if no:
                            member_ids.append(normalize_student_no(no))

                uploader_user = None
                if student_no:
                    student = db.query(SysUser).filter(SysUser.username == student_no).first()
                    if student:
                        uploader_user = student
                    else:
                        created_name = leader_name or roster_no_to_name.get(student_no) or student_no
                        uploader_user = SysUser(username=student_no, password_hash=pwd_context.hash("123456"), real_name=created_name or student_no, role="STUDENT")
                        if is_sqlite:
                            uploader_user.id = int(user_id_counter)
                            user_id_counter += 1
                        db.add(uploader_user)
                        db.flush()
                        exists = db.query(EduClassStudent).filter(EduClassStudent.class_id == class_id, EduClassStudent.student_id == uploader_user.id).first()
                        if not exists:
                            enrollment = EduClassStudent(class_id=class_id, student_id=uploader_user.id)
                            if is_sqlite:
                                enrollment.id = int(class_student_id_counter)
                                class_student_id_counter += 1
                            db.add(enrollment)
                if not uploader_user and leader_name:
                    student = db.query(SysUser).filter(SysUser.real_name == leader_name).first()
                    if student:
                        uploader_user = student
                uploader_id = uploader_user.id if uploader_user else None
                if not leader_name and uploader_user:
                    leader_name = uploader_user.real_name or uploader_user.username or ""
                    if leader_name:
                        member_names.append(leader_name)

                resolved_members = []
                for member_no in member_ids:
                    if not member_no:
                        continue
                    student = db.query(SysUser).filter(SysUser.username == member_no).first()
                    if not student:
                        name_guess = roster_no_to_name.get(member_no) or member_no
                        student = SysUser(username=member_no, password_hash=pwd_context.hash("123456"), real_name=name_guess or member_no, role="STUDENT")
                        if is_sqlite:
                            student.id = int(user_id_counter)
                            user_id_counter += 1
                        db.add(student)
                        db.flush()
                        exists = db.query(EduClassStudent).filter(EduClassStudent.class_id == class_id, EduClassStudent.student_id == student.id).first()
                        if not exists:
                            enrollment = EduClassStudent(class_id=class_id, student_id=student.id)
                            if is_sqlite:
                                enrollment.id = int(class_student_id_counter)
                                class_student_id_counter += 1
                            db.add(enrollment)
                    resolved_members.append(student)
                    if student.real_name:
                        member_names.append(student.real_name)
                member_names = [n for n in dict.fromkeys(member_names) if n]

                team_id = None
                if work_type == "TEAM" and team_name:
                    team_teacher_id = edu_class.teacher_id or current_user.id
                    team = db.query(EduTeam).filter(EduTeam.class_id == class_id, EduTeam.name == team_name).first()
                    if not team:
                        team = EduTeam(class_id=class_id, teacher_id=team_teacher_id, leader_id=uploader_id, name=team_name)
                        if is_sqlite:
                            team.id = int(team_id_counter)
                            team_id_counter += 1
                        db.add(team)
                        db.flush()
                    else:
                        if uploader_id and not team.leader_id:
                            team.leader_id = uploader_id
                    team_id = team.id

                    if uploader_id:
                        exists = db.query(EduTeamMember).filter(
                            EduTeamMember.team_id == team_id,
                            EduTeamMember.student_id == uploader_id
                        ).first()
                        if not exists:
                            team_member = EduTeamMember(team_id=team_id, student_id=uploader_id, role="LEADER")
                            if is_sqlite:
                                team_member.id = int(team_member_id_counter)
                                team_member_id_counter += 1
                            db.add(team_member)

                    for stu in resolved_members:
                        exists = db.query(EduTeamMember).filter(
                            EduTeamMember.team_id == team_id,
                            EduTeamMember.student_id == stu.id
                        ).first()
                        if not exists:
                            team_member = EduTeamMember(team_id=team_id, student_id=stu.id, role="MEMBER")
                            if is_sqlite:
                                team_member.id = int(team_member_id_counter)
                                team_member_id_counter += 1
                            db.add(team_member)

                    for name in member_names:
                        stu = db.query(SysUser).filter(SysUser.real_name == name).first()
                        if not stu:
                            continue
                        exists = db.query(EduTeamMember).filter(
                            EduTeamMember.team_id == team_id,
                            EduTeamMember.student_id == stu.id
                        ).first()
                        if not exists:
                            team_member = EduTeamMember(team_id=team_id, student_id=stu.id, role="MEMBER")
                            if is_sqlite:
                                team_member.id = int(team_member_id_counter)
                                team_member_id_counter += 1
                            db.add(team_member)

                if dedup_key in seen_keys:
                    skipped_count += 1
                    continue

                # 计算最终分数（平均分）
                final_score_val = None
                scores = []
                if judge1_score is not None:
                    scores.append(judge1_score)
                if judge2_score is not None:
                    scores.append(judge2_score)
                if scores:
                    final_score_val = sum(scores) / len(scores)

                work = ResProjectWork(
                    class_id=class_id,
                    uploader_id=uploader_id or current_user.id,
                    title=title,
                    description=description,
                    work_type=work_type,
                    team_id=team_id,
                    team_members=", ".join(member_names) if member_names else None,
                    ppt_url=ppt_url,
                    doc_url=doc_url,
                    video_url=video_url,
                    code_url=code_url,
                    image_urls=",".join(image_urls) if image_urls else None,
                    other_files=json.dumps(other_files, ensure_ascii=False) if other_files else None,
                    is_archived=True,
                    archive_time=datetime.now(),
                    archive_semester=archive_semester,
                    audit_status="APPROVED",
                    upload_mode="TEACHER",
                    judge1_name=judge1_name,
                    judge1_score=judge1_score,
                    judge2_name=judge2_name,
                    judge2_score=judge2_score,
                    final_score=final_score_val
                )
                if is_sqlite:
                    work.id = int(work_id_counter)
                    work_id_counter += 1
                db.add(work)
                db.commit()
                imported_count += 1
                seen_keys.add(dedup_key)

            except Exception as e:
                db.rollback()
                errors.append(f"{sheet_name} 第{idx+1}行：{str(e)}")

    if errors:
        try:
            db.rollback()
        except Exception:
            pass

    return {
        "message": (
            f"【Excel导入v2】成功导入 {imported_count} 条，跳过重复 {skipped_count} 条，失败 {len(errors)} 条"
            + (f"；学生映射：{len(roster_no_to_name)} 条" if roster_no_to_name else "")
            + (f"；新增学生：{created_students}；新增入班：{created_enrollments}" if roster_no_to_name else "")
            + (f"；示例错误：{errors[0]}" if errors else "")
            + (f"；缺失文件：{len(missing_files)}" if missing_files else "")
        ),
        "imported": imported_count,
        "skipped": skipped_count,
        "failed": len(errors),
        "missing_files": missing_files[:20],
        "missing_count": len(missing_files),
        "errors": errors[:10]  # 只返回前10个错误
    }


@router.get("/cos-config")
def get_cos_config_endpoint(
    current_user: SysUser = Depends(get_current_user)
):
    """获取腾讯云COS配置（用于大文件上传）"""
    config = get_cos_config()
    if not config or not config.get("enabled"):
        return {"enabled": False, "message": config.get("message") if isinstance(config, dict) else "COS未配置"}
    return {
        "enabled": True,
        "secretId": config.get("secretId", ""),
        "secretKey": config.get("secretKey", ""),
        "sessionToken": config.get("sessionToken", ""),
        "bucket": config.get("bucket", ""),
        "region": config.get("region", ""),
        "prefix": config.get("prefix", ""),
        "expiredTime": config.get("expiredTime"),
        "startTime": config.get("startTime")
    }


@router.get("/semesters", response_model=List[dict])
def get_semesters(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取学期列表（用于归档）"""
    semesters = db.query(EduSemester).order_by(EduSemester.is_current.desc(), EduSemester.name.desc()).all()
    return [{"id": s.id, "name": s.name, "is_current": s.is_current} for s in semesters]


# ==================== 材料识别相关API ====================

class RecognizeResult(BaseModel):
    """单个文件识别结果"""
    file_name: str
    file_type: str  # ppt, doc, other
    recognized_type: Optional[str] = None  # INDIVIDUAL, TEAM, UNRECOGNIZED
    user_id: Optional[int] = None
    user_name: Optional[str] = None
    team_id: Optional[int] = None
    team_name: Optional[str] = None
    # Excel对接字段
    excel_students: Optional[List[Dict]] = None  # Excel中匹配的学生列表


class RecognizeResponse(BaseModel):
    """识别结果响应"""
    success: List[RecognizeResult]
    unrecognized: List[RecognizeResult]


def _extract_class_name(file_name: str) -> Optional[str]:
    """从文件名提取班级名称 - 匹配 '25大数据一区' 这种格式"""
    # 匹配: 数字 + 大数据/软件/计算机等 + 数字/一二三等区/班/级
    match = re.search(r'(\d{2,4}(?:大数据|data|软件|计算机|网络|物联|人工智能|信安|数媒)[一二三四五六七八九十百\d]*[区班级级])', file_name)
    if match:
        return match.group(1)
    # 匹配: 数字 + 区/班/级 结尾
    match = re.search(r'(\d{2,4}[区班级])', file_name)
    if match:
        return match.group(1)
    return None


def _find_class_by_extracted_name(extracted_class: str, db: Session, current_user: SysUser) -> Optional[EduClass]:
    if not extracted_class:
        return None
    query = db.query(EduClass).filter(
        or_(
            EduClass.name == extracted_class,
            EduClass.name.like(f"%{extracted_class}%")
        )
    )
    if current_user.role != "ADMIN":
        query = query.filter(EduClass.teacher_id == current_user.id)
    candidates = query.all()
    if not candidates:
        return None
    candidates.sort(key=lambda c: (len(c.name or ''), c.name or ''))
    return candidates[0]


def _extract_student_no(file_name: str) -> Optional[str]:
    # 先提取11位学号（25开头，如251040301xx）
    match = re.search(r'(2[5-9]\d{9})', file_name)
    if match:
        return match.group(1)
    # 兼容其他8-12位学号
    match = re.search(r'(\d{8,12})', file_name)
    if match:
        return match.group(1)
    return None


def _normalize_text(text: str) -> str:
    return re.sub(r'[\s\-_—\.·（）()【】\[\]{}<>《》、,，:：;；\'"“”‘’]', '', text or '')


def _remove_parentheses_content(text: str) -> str:
    """去除文件名中的括号及其内容"""
    return re.sub(r'（[^）]*）|\([^)]*\)', '', text)


def _extract_team_info(file_name: str) -> Optional[str]:
    """从文件名提取团队信息 - 支持多种格式"""
    # 匹配"第X组"模式（如：第一组、第十三组）
    match = re.search(r'第([一二三四五六七八九十百]+)组', file_name)
    if match:
        return match.group(0)
    # 匹配"第X小组"模式（如：第一小组）
    match = re.search(r'第([一二三四五六七八九十百]+)小组', file_name)
    if match:
        return match.group(1) + '组'
    # 匹配"第1组"模式
    match = re.search(r'第\s*(\d{1,2})\s*组', file_name)
    if match:
        return match.group(1) + '组'
    # 匹配"第1小组"模式
    match = re.search(r'第\s*(\d{1,2})\s*小组', file_name)
    if match:
        return match.group(1) + '组'
    # 匹配数字+组（如：1组、12组）
    match = re.search(r'(\d{1,2})[\-\_—\s]*组', file_name)
    if match:
        return match.group(1) + '组'
    # 匹配数字+小组（如：1小组）
    match = re.search(r'(\d{1,2})[\-\_—\s]*小组', file_name)
    if match:
        return match.group(1) + '组'
    # 匹配"组"字在开头后跟数字（如：组1）
    match = re.search(r'组[\-\_—\s]*(\d{1,2})', file_name)
    if match:
        return match.group(1) + '组'
    # 匹配"小组"字在开头后跟数字（如：小组1）
    match = re.search(r'小组[\-\_—\s]*(\d{1,2})', file_name)
    if match:
        return match.group(1) + '组'
    # 匹配文件名前缀数字（如：1_AIsongs、2-作品）
    match = re.search(r'^\s*(\d{1,2})[\-\_—\s\.]', file_name)
    if match:
        return match.group(1) + '组'
    return None


def _cn_num_to_arabic(cn: str) -> str:
    """中文数字转换为阿拉伯数字"""
    cn_num_map = {
        '一': '1', '二': '2', '三': '3', '四': '4', '五': '5',
        '六': '6', '七': '7', '八': '8', '九': '9', '十': '10',
        '百': '100'
    }
    result = ''
    for char in cn:
        if char in cn_num_map:
            result += cn_num_map[char]
        elif char.isdigit():
            result += char
    # 处理十的特殊情况（如十三 = 13）
    if '10' in result and len(result) > 2:
        result = result.replace('10', '1', 1)  # 第一个10可能是十
        if len(result) == 1:
            result = '10'
    elif result == '10':
        return '10'
    return result if result else cn


def _convert_chinese_team_name(team_name: str) -> str:
    """将中文组号转换为数字组号，如 '第一组'/'第一小组' -> '1组'"""
    match = re.match(r'第(.+?)(组|小组)$', team_name)
    if match:
        cn_num = match.group(1)
        arabic = _cn_num_to_arabic(cn_num)
        return arabic + '组'
    return team_name


def _normalize_team_name(team_name: str) -> str:
    if not team_name:
        return team_name
    normalized = _convert_chinese_team_name(team_name)
    match = re.match(r'^([一二三四五六七八九十百]+)(组|小组)$', normalized)
    if match:
        arabic = _cn_num_to_arabic(match.group(1))
        return arabic + '组'
    return normalized



# ==================== Excel名单对接 ====================
EXCEL_PATH = "D:/2026上半年项目/2026年3月开发项目/教育平台/25大数据人工智能学生作品/25大数据作品 .xlsx"
_excel_students_cache = None
_excel_teams_cache = None


def _load_excel_roster():
    """加载Excel人员名单"""
    global _excel_students_cache, _excel_teams_cache
    
    if _excel_students_cache is not None:
        return _excel_students_cache, _excel_teams_cache
    
    try:
        import pandas as pd
        path = Path(EXCEL_PATH)
        if not path.exists() and " .xlsx" in str(path):
            alt = str(path).replace(" .xlsx", ".xlsx")
            if Path(alt).exists():
                path = Path(alt)
        df = pd.read_excel(path)
        df.columns = [str(c).strip() for c in df.columns]
        
        students = {}
        teams = {}
        
        def _pick_value(row, cols):
            for col in cols:
                if col in row.index and pd.notna(row[col]):
                    return row[col]
            return None

        member_cols = [
            '组员名称1', '组员名称2', '组员名称3', '组员名称4', '组员名称5',
            '组员名称1 副本', '组员名称1 副本 2', '组员名称1 副本 3', '组员名称1 副本 4'
        ]

        for _, row in df.iterrows():
            team_name = _pick_value(row, ['班组', '班级', '班组名称', '团队', '团队名称'])
            team_name = str(team_name).strip() if team_name is not None else None

            members = []
            leader_name = _pick_value(row, ['组长姓名', '组长', '队长'])
            if leader_name is not None:
                members.append((str(leader_name).strip(), '组长'))
            for col in member_cols:
                if col in row.index and pd.notna(row[col]):
                    val = str(row[col]).strip()
                    if val:
                        members.append((val, '组员'))

            topic_value = _pick_value(row, ['主题', '项目主题', '作品主题'])
            topic = str(topic_value).strip() if topic_value is not None else None

            for name, role in members:
                if name not in students:
                    students[name] = {
                        'name': name,
                        'team': team_name,
                        'role': role,
                        'work_topic': topic
                    }

            if team_name:
                teams[team_name] = [m[0] for m in members]
        
        _excel_students_cache = students
        _excel_teams_cache = teams
        return students, teams
    except Exception as e:
        print(f"加载Excel失败: {e}")
        return {}, {}


def _match_excel_by_name(name: str) -> Optional[Dict]:
    """通过姓名匹配Excel名单"""
    students, _ = _load_excel_roster()
    return students.get(name)


def _match_excel_by_team(team_name: str) -> Optional[List[Dict]]:
    """通过团队名匹配Excel名单"""
    _, teams = _load_excel_roster()
    
    # 中文数字转换
    cn_to_arabic = {'一': '1', '二': '2', '三': '3', '四': '4', '五': '5',
                    '六': '6', '七': '7', '八': '8', '九': '9', '十': '10',
                    '十一': '11', '十二': '12', '十三': '13', '十四': '14', '十五': '15', '十六': '16'}
    
    # 尝试直接匹配
    if team_name in teams:
        members = teams[team_name]
        students, _ = _load_excel_roster()
        return [students[m] for m in members if m in students]
    
    # 尝试转换后匹配
    if '组' in team_name:
        num = team_name.replace('组', '')
        if num in cn_to_arabic:
            num = cn_to_arabic[num]
        converted = num + '组'
        if converted in teams:
            members = teams[converted]
            students, _ = _load_excel_roster()
            return [students[m] for m in members if m in students]
    
    return None


def _match_excel_name_only(file_name: str) -> Optional[Dict]:
    """仅通过姓名在文件名中进行匹配（不依赖班级）"""
    clean_file_name = _remove_parentheses_content(file_name)
    extracted_class = _extract_class_name(clean_file_name)
    if extracted_class:
        clean_file_name = clean_file_name.replace(extracted_class, '')
    normalized_file_name = _normalize_text(clean_file_name)
    if not normalized_file_name:
        return None

    students, _ = _load_excel_roster()
    best_match = None
    best_len = 0
    for name in students.keys():
        normalized_name = _normalize_text(name)
        if normalized_name and normalized_name in normalized_file_name:
            if len(normalized_name) > best_len:
                best_len = len(normalized_name)
                best_match = students.get(name)
    return best_match


def _get_excel_class_candidates() -> List[str]:
    students, teams = _load_excel_roster()
    classes = set()
    for team_name in teams.keys():
        extracted = _extract_class_name(team_name)
        if extracted:
            classes.add(extracted)
    for info in students.values():
        team_name = info.get('team') or ''
        extracted = _extract_class_name(team_name)
        if extracted:
            classes.add(extracted)
    return sorted(classes, key=lambda x: (len(x), x))


@router.get("/excel-search")
def excel_search(
    q: str = Query(...),
    kind: str = Query("person_or_team"),
    limit: int = Query(20, ge=1, le=50),
    current_user: SysUser = Depends(get_current_user)
):
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="只有教师可以操作")

    query = str(q or "").strip()
    if not query:
        return []

    students, teams = _load_excel_roster()
    if kind == "class":
        options = _get_excel_class_candidates()
    elif kind == "name":
        options = list(students.keys())
    elif kind == "team":
        options = list(teams.keys())
    else:
        options = list(students.keys()) + list(teams.keys())

    normalized_query = _normalize_text(query).lower()
    results = []
    for opt in options:
        normalized_opt = _normalize_text(str(opt)).lower()
        if normalized_query in normalized_opt:
            results.append(opt)

    results = sorted(set(results), key=lambda x: (len(str(x)), str(x)))
    return results[:limit]


def _recognize_single_file(file_name: str, class_id: int, db: Session, class_students: list = None, class_name: Optional[str] = None) -> RecognizeResult:
    """识别单个文件 - 优化版识别算法"""
    # 获取文件扩展名判断类型
    lower_name = file_name.lower()
    if lower_name.endswith(('.ppt', '.pptx')):
        file_type = 'ppt'
    elif lower_name.endswith(('.doc', '.docx')):
        file_type = 'doc'
    else:
        file_type = 'other'

    result = RecognizeResult(file_name=file_name, file_type=file_type)
    result.excel_students = []  # Excel匹配结果

    # 1. 去除括号内容（如 (1)、(2)）
    clean_file_name = _remove_parentheses_content(file_name)

    # 2. 提取并去除班级名称
    extracted_class = _extract_class_name(clean_file_name)
    if extracted_class:
        clean_file_name = clean_file_name.replace(extracted_class, '')

    # 如果传入了class_name，也去除
    if class_name:
        clean_file_name = clean_file_name.replace(class_name, '')

    normalized_file_name = _normalize_text(clean_file_name)

    # 3. 姓名精确匹配优先（因为样例中姓名总是在前面）
    if class_students is None:
        class_students = db.query(SysUser, EduClassStudent).join(EduClassStudent).filter(
            EduClassStudent.class_id == class_id
        ).all()

    # 先尝试精确匹配（文件名包含完整姓名）
    for student, _ in class_students:
        if student.real_name and len(student.real_name) >= 2:
            normalized_name = _normalize_text(student.real_name)
            if normalized_name and normalized_name in normalized_file_name:
                result.recognized_type = 'INDIVIDUAL'
                result.user_id = student.id
                result.user_name = student.real_name
                # 尝试Excel匹配
                if student.real_name:
                    excel_match = _match_excel_by_name(student.real_name)
                    if excel_match:
                        result.excel_students.append(excel_match)
                return result

    # 4. 学号匹配 - 在清理后的文件名中查找
    student_no = _extract_student_no(clean_file_name)
    if student_no:
        student = db.query(SysUser).join(EduClassStudent).filter(
            SysUser.username == student_no,
            EduClassStudent.class_id == class_id
        ).first()
        if student:
            result.recognized_type = 'INDIVIDUAL'
            result.user_id = student.id
            result.user_name = student.real_name or student.username
            return result

    # 5. 团队匹配
    team_match = _extract_team_info(file_name)
    if team_match:
        # 先尝试直接匹配
        team = db.query(EduTeam).filter(
            EduTeam.class_id == class_id,
            or_(
                EduTeam.name.like(f"%{team_match}%"),
                EduTeam.name == team_match,
                EduTeam.name.like(f"%第{team_match}%")
            )
        ).first()
        
        # 如果没匹配到，尝试转换中文数字后匹配（如：第一组/一组 -> 1组）
        if not team:
            converted = _normalize_team_name(team_match)
            team = db.query(EduTeam).filter(
                EduTeam.class_id == class_id,
                or_(
                    EduTeam.name == converted,
                    EduTeam.name.like(f"%{converted}%")
                )
            ).first()
            if team:
                result.recognized_type = 'TEAM'
                result.team_id = team.id
                result.team_name = team.name
                return result
        
        if team:
            result.recognized_type = 'TEAM'
            result.team_id = team.id
            result.team_name = team.name
            # 尝试Excel匹配
            excel_match = _match_excel_by_team(team.name)
            if excel_match:
                result.excel_students = excel_match
            return result
        
        # 即使数据库中没有对应团队，只要文件名包含组号，也识别为团队作品
        # 使用转换后的组号作为团队名（如：第一组 -> 1组）
        final_team_name = _normalize_team_name(team_match)
        result.recognized_type = 'TEAM'
        result.team_id = None  # 未关联到具体团队
        result.team_name = final_team_name  # 使用转换后的组号作为团队名
        # 尝试Excel匹配
        excel_match = _match_excel_by_team(final_team_name)
        if excel_match:
            result.excel_students = excel_match
        return result

    # 6. 模糊姓名匹配
    for student, _ in class_students:
        if student.real_name and len(student.real_name) >= 2:
            normalized_name = _normalize_text(student.real_name)
            if normalized_name and (normalized_file_name.startswith(normalized_name) or normalized_file_name.endswith(normalized_name)):
                result.recognized_type = 'INDIVIDUAL'
                result.user_id = student.id
                result.user_name = student.real_name
                # 尝试Excel匹配
                if student.real_name:
                    excel_match = _match_excel_by_name(student.real_name)
                    if excel_match:
                        result.excel_students.append(excel_match)
                return result

    # 7. 班级团队模糊匹配
    teams = db.query(EduTeam).filter(EduTeam.class_id == class_id).all()
    for team in teams:
        if team.name and team.name in file_name:
            result.recognized_type = 'TEAM'
            result.team_id = team.id
            result.team_name = team.name
            return result

    # 6. Excel名单备选匹配 - 只识别有明确学生标识的文件
    # 只识别这两种格式：
    # 1. 学号+姓名：25104030102王梦霞.docx
    # 2. 班级+姓名：25大数据一区李云亮.docx
    if not result.recognized_type or result.recognized_type == 'UNRECOGNIZED':
        excel_students, _ = _load_excel_roster()

        has_student_no = bool(re.search(r'(2[5-9]\d{9})', clean_file_name))
        has_class_prefix = bool(extracted_class) or bool(class_name and class_name in file_name) or bool(re.search(r'(\d{2,4}(?:大数据|data|软件|计算机)[一二三四五六七八九十百\d]*[区班级级]?)', file_name))

        if has_student_no or has_class_prefix:
            for name in excel_students.keys():
                normalized_excel_name = _normalize_text(name)
                if normalized_excel_name and normalized_excel_name in normalized_file_name:
                    matched = _match_excel_by_name(name)
                    if matched:
                        result.recognized_type = 'INDIVIDUAL'
                        result.user_name = matched['name']
                        result.excel_students.append(matched)
                        break
            
            # 团队匹配
            if not result.recognized_type or result.recognized_type == 'UNRECOGNIZED':
                if team_match:
                    final_team_name = _normalize_team_name(team_match)
                    excel_match = _match_excel_by_team(final_team_name)
                    if excel_match:
                        result.recognized_type = 'TEAM'
                        result.team_name = final_team_name
                        result.excel_students = excel_match

    if not result.recognized_type:
        name_only_match = _match_excel_name_only(file_name)
        if name_only_match:
            result.user_name = name_only_match.get('name')
            result.excel_students.append(name_only_match)
            result.recognized_type = 'INDIVIDUAL'

    # 未能识别 - 只有既没有数据库匹配也没有Excel匹配时才标记为未识别
    if not result.recognized_type:
        result.recognized_type = 'UNRECOGNIZED'
    elif result.recognized_type == 'INDIVIDUAL':
        if not result.user_id and not result.user_name and result.excel_students == []:
            result.recognized_type = 'UNRECOGNIZED'
    elif result.recognized_type == 'TEAM':
        if not result.team_id and not result.team_name and result.excel_students == []:
            result.recognized_type = 'UNRECOGNIZED'
    
    return result


@router.post("/recognize-materials", response_model=RecognizeResponse)
async def recognize_materials(
    class_id: Optional[str] = Form(None),
    archive_semester: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
    ppt_zip: UploadFile = File(None),
    doc_zip: UploadFile = File(None),
    other_zip: UploadFile = File(None)
):
    """识别材料 - 解压压缩包并识别归属"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="只有教师可以操作")

    class_id_value = None
    if class_id is not None:
        class_id_str = str(class_id).strip()
        if class_id_str and class_id_str.lower() != "null":
            try:
                class_id_value = int(class_id_str)
            except Exception:
                raise HTTPException(status_code=400, detail="班级参数格式错误")

    archive_semester_value = None
    if archive_semester is not None:
        archive_semester_str = str(archive_semester).strip()
        if archive_semester_str:
            archive_semester_value = archive_semester_str

    # 临时目录
    temp_dir = BASE_DIR / "backend" / "uploads" / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    extracted_dirs = []

    async def extract_zip(upload_file: UploadFile, material_type: str) -> List[Path]:
        """解压压缩包并返回文件列表"""
        if not upload_file:
            return []
        
        # 验证文件扩展名
        if not validate_file_extension(upload_file.filename):
            raise HTTPException(status_code=400, detail=f"不支持的文件类型: {upload_file.filename}")
        
        zip_path = temp_dir / f"{uuid.uuid4()}_{material_type}.zip"
        extracted_dir = temp_dir / f"extract_{uuid.uuid4().hex}_{material_type}"

        try:
            with zip_path.open("wb") as buffer:
                content = await upload_file.read()
                buffer.write(content)

            extracted_dir.mkdir(parents=True, exist_ok=True)
            extracted_dirs.append(extracted_dir)

            with zipfile.ZipFile(zip_path, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    name = _fix_zip_filename(info.filename or "", info)
                    name = name.replace("\\", "/")
                    if not name or name.startswith("/") or name.startswith("\\"):
                        continue
                    if any(part in ("..", "") for part in name.split("/")):
                        continue
                    target = extracted_dir / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info, "r") as src, target.open("wb") as dst:
                        shutil.copyfileobj(src, dst)

            # 返回文件列表（排除文件夹）
            files = [p for p in extracted_dir.rglob("*") if p.is_file()]
            return files
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"解压{material_type}失败: {str(e)}")
        finally:
            try:
                zip_path.unlink(missing_ok=True)
            except Exception:
                pass

    # 解压各压缩包
    ppt_files = await extract_zip(ppt_zip, 'ppt')
    doc_files = await extract_zip(doc_zip, 'doc')
    other_files = await extract_zip(other_zip, 'other')

    if class_id_value:
        class_query = db.query(EduClass).filter(EduClass.id == class_id_value)
        if current_user.role != "ADMIN":
            class_query = class_query.filter(EduClass.teacher_id == current_user.id)
        edu_class = class_query.first()
        if not edu_class:
            raise HTTPException(status_code=404, detail="班级不存在或无权限")

        class_students = db.query(SysUser, EduClassStudent).join(EduClassStudent).filter(
            EduClassStudent.class_id == class_id_value
        ).all()

        all_results = []
        for f in ppt_files:
            result = _recognize_single_file(f.name, class_id_value, db, class_students, edu_class.name)
            all_results.append(result)
        for f in doc_files:
            result = _recognize_single_file(f.name, class_id_value, db, class_students, edu_class.name)
            all_results.append(result)
        for f in other_files:
            result = _recognize_single_file(f.name, class_id_value, db, class_students, edu_class.name)
            all_results.append(result)
    else:
        def build_unrecognized(file_name: str) -> RecognizeResult:
            lower_name = file_name.lower()
            if lower_name.endswith(('.ppt', '.pptx')):
                file_type = 'ppt'
            elif lower_name.endswith(('.doc', '.docx')):
                file_type = 'doc'
            else:
                file_type = 'other'
            return RecognizeResult(file_name=file_name, file_type=file_type, recognized_type='UNRECOGNIZED')

        all_results = []
        class_cache = {}
        student_cache = {}

        def recognize_with_auto_class(file_name: str) -> RecognizeResult:
            extracted_class = _extract_class_name(file_name)
            edu_class = None
            if extracted_class:
                edu_class = class_cache.get(extracted_class)
                if edu_class is None:
                    edu_class = _find_class_by_extracted_name(extracted_class, db, current_user)
                    class_cache[extracted_class] = edu_class
            if not edu_class:
                result = build_unrecognized(file_name)
                name_only_match = _match_excel_name_only(file_name)
                if name_only_match:
                    result.user_name = name_only_match.get('name')
                    result.excel_students = [name_only_match]
                    result.recognized_type = 'INDIVIDUAL'
                return result
            if edu_class.id not in student_cache:
                student_cache[edu_class.id] = db.query(SysUser, EduClassStudent).join(EduClassStudent).filter(
                    EduClassStudent.class_id == edu_class.id
                ).all()
            class_students = student_cache[edu_class.id]
            return _recognize_single_file(file_name, edu_class.id, db, class_students, edu_class.name)

        for f in ppt_files:
            all_results.append(recognize_with_auto_class(f.name))
        for f in doc_files:
            all_results.append(recognize_with_auto_class(f.name))
        for f in other_files:
            all_results.append(recognize_with_auto_class(f.name))

    # 清理临时目录
    for extracted_dir in extracted_dirs:
        try:
            shutil.rmtree(extracted_dir, ignore_errors=True)
        except Exception:
            pass

    # 分离成功和未能识别
    success = [r for r in all_results if r.recognized_type != 'UNRECOGNIZED']
    unrecognized = [r for r in all_results if r.recognized_type == 'UNRECOGNIZED']

    # 未能识别的置顶
    unrecognized.sort(key=lambda x: x.file_name)

    return RecognizeResponse(success=success, unrecognized=unrecognized)


class MaterialConfirmItem(BaseModel):
    """需要确认保存的材料项"""
    file_name: str
    file_type: str
    new_file_name: Optional[str] = None  # 教师修改后的名称
    recognized_type: str  # INDIVIDUAL, TEAM
    user_id: Optional[int] = None
    team_id: Optional[int] = None
    file_path: Optional[str] = None  # 临时文件路径


@router.post("/confirm-materials")
async def confirm_materials(
    class_id: int = Form(...),
    archive_semester: str = Form(...),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
    ppt_zip: UploadFile = File(None),
    doc_zip: UploadFile = File(None),
    other_zip: UploadFile = File(None),
    materials_json: str = Form(...)  # JSON字符串
):
    """确认并保存识别后的材料"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="只有教师可以操作")

    # 验证班级
    class_query = db.query(EduClass).filter(EduClass.id == class_id)
    if current_user.role != "ADMIN":
        class_query = class_query.filter(EduClass.teacher_id == current_user.id)
    edu_class = class_query.first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在或无权限")

    # 解析材料列表
    try:
        materials = json.loads(materials_json)
    except Exception:
        raise HTTPException(status_code=400, detail="材料数据格式错误")

    # 临时目录
    temp_dir = BASE_DIR / "backend" / "uploads" / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    # 先保存上传的压缩包到临时目录
    zip_files = {}
    for material_type, upload_file in [('ppt', ppt_zip), ('doc', doc_zip), ('other', other_zip)]:
        if upload_file:
            zip_path = temp_dir / f"{uuid.uuid4()}_{material_type}.zip"
            with zip_path.open("wb") as buffer:
                content = await upload_file.read()
                buffer.write(content)
            zip_files[material_type] = zip_path

    # 解压所有压缩包
    all_files = {}  # file_name -> file_path
    for material_type, zip_path in zip_files.items():
        extracted_dir = temp_dir / f"extract_{uuid.uuid4().hex}_{material_type}"
        try:
            extracted_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zip_path, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    name = _fix_zip_filename(info.filename or "", info)
                    name = name.replace("\\", "/")
                    if not name or name.startswith("/"):
                        continue
                    target = extracted_dir / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info, "r") as src, target.open("wb") as dst:
                        shutil.copyfileobj(src, dst)

            for p in extracted_dir.rglob("*"):
                if p.is_file():
                    all_files[p.name] = p
        except Exception:
            pass
        finally:
            try:
                zip_path.unlink(missing_ok=True)
            except Exception:
                pass

    # 创建作品记录
    works_created = 0

    # 按个人和团队分组
    individual_works = {}  # user_id -> materials
    team_works = {}  # team_id -> materials

    unresolved_names = []
    for item in materials:
        file_name = item.get('file_name')
        # 查找对应文件
        file_path = None
        for name, path in all_files.items():
            if file_name in name or name in file_name:
                file_path = path
                break

        if not file_path:
            continue

        recognized_type = item.get('recognized_type')
        if recognized_type == 'INDIVIDUAL':
            user_id = item.get('user_id')
            if not user_id:
                user_name = str(item.get('user_name') or '').strip()
                if user_name:
                    user = db.query(SysUser).join(EduClassStudent).filter(
                        EduClassStudent.class_id == class_id,
                        SysUser.real_name == user_name
                    ).first()
                    if not user:
                        user = db.query(SysUser).join(EduClassStudent).filter(
                            EduClassStudent.class_id == class_id,
                            SysUser.username == user_name
                        ).first()
                    if user:
                        user_id = user.id
                        item['user_id'] = user_id
                if not user_id:
                    unresolved_names.append(user_name or file_name)
            if user_id:
                if user_id not in individual_works:
                    individual_works[user_id] = []
                individual_works[user_id].append({
                    'file_path': file_path,
                    'file_type': item.get('file_type'),
                    'new_name': item.get('new_file_name')
                })
        elif recognized_type == 'TEAM':
            team_id = item.get('team_id')
            if not team_id:
                team_name = str(item.get('team_name') or '').strip()
                if team_name:
                    team_name = _normalize_team_name(team_name)
                if not team_name:
                    team_match = _extract_team_info(file_name or '')
                    team_name = _normalize_team_name(team_match) if team_match else ''
                if team_name:
                    team = db.query(EduTeam).filter(
                        EduTeam.class_id == class_id,
                        EduTeam.name == team_name
                    ).first()
                    if not team:
                        team = EduTeam(
                            class_id=class_id,
                            teacher_id=current_user.id,
                            name=team_name
                        )
                        db.add(team)
                        db.flush()
                    team_id = team.id
                    item['team_id'] = team_id
            if team_id:
                if team_id not in team_works:
                    team_works[team_id] = []
                team_works[team_id].append({
                    'file_path': file_path,
                    'file_type': item.get('file_type'),
                    'new_name': item.get('new_file_name')
                })

    if unresolved_names:
        uniq = sorted(set([n for n in unresolved_names if n]))
        detail = '，'.join(uniq[:8])
        raise HTTPException(status_code=400, detail=f"以下姓名未在班级名单中：{detail}")

    # 获取学期信息
    semester = db.query(EduSemester).filter(EduSemester.name == archive_semester).first()

    # 存储基础路径
    storage_base = WORKS_DIR / "works" / archive_semester / f"class_{class_id}"

    # 保存个人作品
    for user_id, items in individual_works.items():
        user = db.query(SysUser).filter(SysUser.id == user_id).first()
        if not user:
            continue

        user_dir = storage_base / "个人" / f"user_{user_id}"
        user_dir.mkdir(parents=True, exist_ok=True)

        # 查找该用户的作品或创建新的
        existing_work = db.query(ResProjectWork).filter(
            ResProjectWork.uploader_id == user_id,
            ResProjectWork.class_id == class_id,
            ResProjectWork.archive_semester == archive_semester
        ).first()

        if existing_work:
            work = existing_work
        else:
            work = ResProjectWork(
                uploader_id=user_id,
                class_id=class_id,
                title=f"{user.real_name or user.username}的作品",
                work_type='INDIVIDUAL',
                archive_semester=archive_semester,
                upload_mode='TEACHER',
                is_archived=True
            )
            db.add(work)
            db.flush()

        # 保存文件
        for item in items:
            file_path = item['file_path']
            file_type = item['file_type']
            new_name = item['new_name'] or file_path.name

            dst = user_dir / file_type / new_name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file_path, dst)
            rel_path = str(dst.relative_to(WORKS_DIR))
            stored_url = rel_path
            if cos_uploader.enabled:
                cos_key = rel_path.replace("\\", "/")
                success, url, err = upload_to_cos(str(dst), cos_key)
                try:
                    dst.unlink(missing_ok=True)
                except Exception:
                    pass
                if not success:
                    raise HTTPException(status_code=400, detail=err or "COS上传失败")
                stored_url = url

            # 保存文件 - 同类型多个文件时追加而非覆盖
            if file_type == 'ppt':
                if not work.ppt_url:
                    work.ppt_url = stored_url
                else:
                    # 已有PPT，追加到other_files
                    current = []
                    try:
                        current = json.loads(work.other_files) if work.other_files else []
                    except Exception:
                        current = []
                    if not isinstance(current, list):
                        current = []
                    # 追加PPT到附件列表
                    current.append({'path': stored_url, 'title': new_name, 'description': '额外PPT'})
                    work.other_files = json.dumps(current, ensure_ascii=False) if current else None
            elif file_type == 'doc':
                if not work.doc_url:
                    work.doc_url = stored_url
                else:
                    current = []
                    try:
                        current = json.loads(work.other_files) if work.other_files else []
                    except Exception:
                        current = []
                    if not isinstance(current, list):
                        current = []
                    current.append({'path': stored_url, 'title': new_name, 'description': '额外文档'})
                    work.other_files = json.dumps(current, ensure_ascii=False) if current else None
            elif file_type == 'other':
                current = []
                try:
                    current = json.loads(work.other_files) if work.other_files else []
                except Exception:
                    current = []
                if not isinstance(current, list):
                    current = []
                current.append({'path': stored_url, 'title': new_name, 'description': ''})
                work.other_files = json.dumps(current, ensure_ascii=False) if current else None

        works_created += 1

    # 保存团队作品
    for team_id, items in team_works.items():
        team = db.query(EduTeam).filter(EduTeam.id == team_id).first()
        if not team:
            continue

        team_dir = storage_base / "团队" / f"team_{team_id}"
        team_dir.mkdir(parents=True, exist_ok=True)

        # 查找该团队的作品或创建新的
        existing_work = db.query(ResProjectWork).filter(
            ResProjectWork.team_id == team_id,
            ResProjectWork.class_id == class_id,
            ResProjectWork.archive_semester == archive_semester
        ).first()

        if existing_work:
            work = existing_work
        else:
            work = ResProjectWork(
                team_id=team_id,
                class_id=class_id,
                title=team.name,
                work_type='TEAM',
                archive_semester=archive_semester,
                upload_mode='TEACHER',
                is_archived=True
            )
            db.add(work)
            db.flush()

        # 保存文件
        for item in items:
            file_path = item['file_path']
            file_type = item['file_type']
            new_name = item['new_name'] or file_path.name

            dst = team_dir / file_type / new_name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file_path, dst)
            rel_path = str(dst.relative_to(WORKS_DIR))
            stored_url = rel_path
            if cos_uploader.enabled:
                cos_key = rel_path.replace("\\", "/")
                success, url, err = upload_to_cos(str(dst), cos_key)
                try:
                    dst.unlink(missing_ok=True)
                except Exception:
                    pass
                if not success:
                    raise HTTPException(status_code=400, detail=err or "COS上传失败")
                stored_url = url

            # 保存文件 - 同类型多个文件时追加而非覆盖
            if file_type == 'ppt':
                if not work.ppt_url:
                    work.ppt_url = stored_url
                else:
                    # 已有PPT，追加到other_files
                    current = []
                    try:
                        current = json.loads(work.other_files) if work.other_files else []
                    except Exception:
                        current = []
                    if not isinstance(current, list):
                        current = []
                    # 追加PPT到附件列表
                    current.append({'path': stored_url, 'title': new_name, 'description': '额外PPT'})
                    work.other_files = json.dumps(current, ensure_ascii=False) if current else None
            elif file_type == 'doc':
                if not work.doc_url:
                    work.doc_url = stored_url
                else:
                    current = []
                    try:
                        current = json.loads(work.other_files) if work.other_files else []
                    except Exception:
                        current = []
                    if not isinstance(current, list):
                        current = []
                    current.append({'path': stored_url, 'title': new_name, 'description': '额外文档'})
                    work.other_files = json.dumps(current, ensure_ascii=False) if current else None
            elif file_type == 'other':
                current = []
                try:
                    current = json.loads(work.other_files) if work.other_files else []
                except Exception:
                    current = []
                if not isinstance(current, list):
                    current = []
                current.append({'path': stored_url, 'title': new_name, 'description': ''})
                work.other_files = json.dumps(current, ensure_ascii=False) if current else None

        works_created += 1

    # 清理临时文件
    for path in all_files.values():
        try:
            path.unlink(missing_ok=True)
        except Exception:
            pass

    db.commit()

    return {"message": f"成功创建/更新{works_created}个作品", "works_created": works_created}


@router.post("/re-recognize")
async def re_recognize(
    class_id: int = Form(...),
    archive_semester: str = Form(...),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
    ppt_zip: UploadFile = File(None),
    doc_zip: UploadFile = File(None),
    other_zip: UploadFile = File(None)
):
    """重新识别已有材料"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="只有教师可以操作")

    # 验证班级
    class_query = db.query(EduClass).filter(EduClass.id == class_id)
    if current_user.role != "ADMIN":
        class_query = class_query.filter(EduClass.teacher_id == current_user.id)
    edu_class = class_query.first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在或无权限")

    # 获取该班级的所有作品
    works = db.query(ResProjectWork).filter(
        ResProjectWork.class_id == class_id,
        ResProjectWork.archive_semester == archive_semester
    ).all()

    # 临时目录
    temp_dir = BASE_DIR / "backend" / "uploads" / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    extracted_dirs = []

    async def extract_zip(upload_file: UploadFile, material_type: str) -> dict:
        """解压压缩包并返回文件名到路径的映射"""
        if not upload_file:
            return {}
        
        # 验证文件扩展名
        if not validate_file_extension(upload_file.filename):
            raise HTTPException(status_code=400, detail=f"不支持的文件类型: {upload_file.filename}")
        
        zip_path = temp_dir / f"{uuid.uuid4()}_{material_type}.zip"
        extracted_dir = temp_dir / f"extract_{uuid.uuid4().hex}_{material_type}"

        try:
            with zip_path.open("wb") as buffer:
                content = await upload_file.read()
                buffer.write(content)

            extracted_dir.mkdir(parents=True, exist_ok=True)
            extracted_dirs.append(extracted_dir)

            with zipfile.ZipFile(zip_path, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    # 处理中文编码
                    name = info.filename or ""
                    if name:
                        try:
                            # 尝试用UTF-8解码
                            name.encode('ascii')
                        except UnicodeEncodeError:
                            # 可能是中文编码，尝试修复
                            try:
                                name = name.encode('cp437').decode('gbk')
                            except:
                                pass
                    name = name.replace("\\", "/")
                    if not name or name.startswith("/"):
                        continue
                    target = extracted_dir / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info, "r") as src, target.open("wb") as dst:
                        shutil.copyfileobj(src, dst)

            result = {}
            for p in extracted_dir.rglob("*"):
                if p.is_file():
                    result[p.name] = p
            return result
        except Exception:
            return {}
        finally:
            try:
                zip_path.unlink(missing_ok=True)
            except Exception:
                pass

    # 解压压缩包
    ppt_files = await extract_zip(ppt_zip, 'ppt')
    doc_files = await extract_zip(doc_zip, 'doc')
    other_files = await extract_zip(other_zip, 'other')

    all_files = {**ppt_files, **doc_files, **other_files}

    # 重新识别并更新每个作品
    updated_count = 0

    for work in works:
        # 根据作品类型获取归属信息
        if work.work_type == 'INDIVIDUAL' and work.uploader_id:
            user = db.query(SysUser).filter(SysUser.id == work.uploader_id).first()
            if user:
                # 尝试匹配文件
                for file_name, file_path in all_files.items():
                    # 尝试学号匹配
                    if user.username and user.username in file_name:
                        recognized = _recognize_single_file(file_name, class_id, db, None, edu_class.name)
                        if recognized.recognized_type != 'UNRECOGNIZED':
                            # 更新作品文件
                            file_type = 'doc' if file_name.lower().endswith(('.doc', '.docx')) else ('ppt' if file_name.lower().endswith(('.ppt', '.pptx')) else 'other')
                            storage_dir = WORKS_DIR / "works" / archive_semester / f"class_{class_id}" / "个人" / f"user_{user.id}" / file_type
                            storage_dir.mkdir(parents=True, exist_ok=True)
                            dst = storage_dir / file_name
                            shutil.copy2(file_path, dst)
                            rel_path = str(dst.relative_to(WORKS_DIR))
                            stored_url = rel_path
                            if cos_uploader.enabled:
                                cos_key = rel_path.replace("\\", "/")
                                success, url, err = upload_to_cos(str(dst), cos_key)
                                try:
                                    dst.unlink(missing_ok=True)
                                except Exception:
                                    pass
                                if not success:
                                    raise HTTPException(status_code=400, detail=err or "COS上传失败")
                                stored_url = url

                            if file_type == 'ppt':
                                work.ppt_url = stored_url
                            elif file_type == 'doc':
                                work.doc_url = stored_url
                            else:
                                current = []
                                try:
                                    current = json.loads(work.other_files) if work.other_files else []
                                except Exception:
                                    current = []
                                if not isinstance(current, list):
                                    current = []
                                if stored_url not in current:
                                    current.append(stored_url)
                                work.other_files = json.dumps(current, ensure_ascii=False) if current else None
                            updated_count += 1
                            break
        elif work.work_type == 'TEAM' and work.team_id:
            team = db.query(EduTeam).filter(EduTeam.id == work.team_id).first()
            if team:
                for file_name, file_path in all_files.items():
                    # 尝试团队名称匹配
                    if team.name and team.name in file_name:
                        recognized = _recognize_single_file(file_name, class_id, db, None, edu_class.name)
                        if recognized.recognized_type != 'UNRECOGNIZED':
                            file_type = 'doc' if file_name.lower().endswith(('.doc', '.docx')) else ('ppt' if file_name.lower().endswith(('.ppt', '.pptx')) else 'other')
                            storage_dir = WORKS_DIR / "works" / archive_semester / f"class_{class_id}" / "团队" / f"team_{team.id}" / file_type
                            storage_dir.mkdir(parents=True, exist_ok=True)
                            dst = storage_dir / file_name
                            shutil.copy2(file_path, dst)
                            rel_path = str(dst.relative_to(WORKS_DIR))
                            stored_url = rel_path
                            if cos_uploader.enabled:
                                cos_key = rel_path.replace("\\", "/")
                                success, url, err = upload_to_cos(str(dst), cos_key)
                                try:
                                    dst.unlink(missing_ok=True)
                                except Exception:
                                    pass
                                if not success:
                                    raise HTTPException(status_code=400, detail=err or "COS上传失败")
                                stored_url = url

                            if file_type == 'ppt':
                                work.ppt_url = stored_url
                            elif file_type == 'doc':
                                work.doc_url = stored_url
                            else:
                                current = []
                                try:
                                    current = json.loads(work.other_files) if work.other_files else []
                                except Exception:
                                    current = []
                                if not isinstance(current, list):
                                    current = []
                                if stored_url not in current:
                                    current.append(stored_url)
                                work.other_files = json.dumps(current, ensure_ascii=False) if current else None
                            updated_count += 1
                            break

    # 清理临时目录
    for extracted_dir in extracted_dirs:
        try:
            shutil.rmtree(extracted_dir, ignore_errors=True)
        except Exception:
            pass

    db.commit()

    return {"message": f"成功更新{updated_count}个作品", "updated_count": updated_count}
