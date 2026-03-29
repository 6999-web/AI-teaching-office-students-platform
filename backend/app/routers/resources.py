from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
import os
import shutil
import subprocess
import tempfile
import mimetypes
import uuid
import json
from jose import jwt, JWTError
from backend.app.models.models import SysUser, ResProjectWork, EduClass, EduClassStudent, EduTeam, EduTeamMember, get_db
from backend.app.routers.auth import get_current_user, get_current_user_optional
from backend.app.config import UPLOAD_DIR, MAX_FILE_SIZE, SECRET_KEY, ALGORITHM
from backend.app import socket_service
from backend.app.utils.cos_utils import cos_uploader, upload_bytes_to_cos
from backend.app.services.notification_service import NotificationService
from fastapi.responses import RedirectResponse

router = APIRouter(prefix="/api/v1/resources", tags=["资源与作品"])
BASE_DIR = Path(__file__).resolve().parents[3]

# 作品文件存储目录
WORKS_DIR = BASE_DIR / "backend" / "uploads" / "works"

# 允许的文件扩展名白名单
ALLOWED_EXTENSIONS = {'.ppt', '.pptx', '.doc', '.docx', '.pdf', '.zip', '.rar', '.mp4', '.avi', '.mov', '.png', '.jpg', '.jpeg', '.gif', '.py', '.java', '.js', '.html', '.css', '.txt', '.md', '.xls', '.xlsx'}


def validate_file_extension(filename: Optional[str]) -> bool:
    """验证文件扩展名是否在白名单中"""
    if not filename:
        return False
    ext = Path(filename).suffix.lower()
    return ext in ALLOWED_EXTENSIONS


# ==================== Pydantic Models ====================
class ResourceCreate(BaseModel):
    class_id: int
    title: str
    team_members: Optional[str] = None
    category: str = "NORMAL"  # NORMAL, PRACTICE, INTRO_A
    practice_tag: Optional[str] = None
    work_type: str = "INDIVIDUAL"  # INDIVIDUAL / TEAM
    team_id: Optional[int] = None


class ResourceResponse(BaseModel):
    id: int
    uploader_name: str
    title: str
    team_members: Optional[str]
    category: str
    practice_tag: Optional[str]
    audit_status: str
    is_downloadable: bool
    created_at: datetime
    # 原有字段
    file_url: Optional[str]
    # 新增多文件字段
    ppt_url: Optional[str] = None
    doc_url: Optional[str] = None
    video_url: Optional[str] = None
    image_urls: Optional[str] = None
    code_url: Optional[str] = None
    other_files: Optional[str] = None
    description: Optional[str] = None
    upload_mode: Optional[str] = None
    resource_type: Optional[str] = None
    # 归档相关字段
    work_type: Optional[str] = "INDIVIDUAL"
    team_id: Optional[int] = None
    is_archived: bool = False
    archive_time: Optional[datetime] = None
    archive_semester: Optional[str] = None


class AuditRequest(BaseModel):
    audit_status: str  # APPROVED, REJECTED
    reject_reason: Optional[str] = None


# ==================== 工具函数 ====================
def save_upload_file(upload_file: UploadFile, destination: Path) -> None:
    """保存上传的文件"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as buffer:
        buffer.write(upload_file.file.read())


def resolve_file_path(file_url: str) -> Path:
    path = Path(file_url)
    if path.is_absolute():
        return path
    cwd_candidate = (Path.cwd() / path).resolve()
    if cwd_candidate.exists():
        return cwd_candidate
    return (BASE_DIR / path).resolve()


def resolve_user_from_token(db: Session, token: Optional[str]) -> Optional[SysUser]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return None
    except JWTError:
        return None
    return db.query(SysUser).filter(SysUser.username == username).first()


def build_content_disposition(filename: str, disposition: str) -> str:
    ascii_name = filename.encode("ascii", "ignore").decode("ascii") or "download"
    encoded_name = quote(filename)
    return f'{disposition}; filename="{ascii_name}"; filename*=UTF-8\'\'{encoded_name}'


def resolve_soffice_path() -> Optional[str]:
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

    registry_path = resolve_soffice_from_registry()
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


def normalize_work_type(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    upper = str(value).strip().upper()
    if upper in ["INDIVIDUAL", "TEAM"]:
        return upper
    return None


def infer_student_team_id(db: Session, class_id: int, student_id: int) -> Optional[int]:
    row = (
        db.query(EduTeamMember.team_id)
        .join(EduTeam, EduTeam.id == EduTeamMember.team_id)
        .filter(EduTeam.class_id == class_id, EduTeamMember.student_id == student_id)
        .order_by(EduTeamMember.joined_at.desc(), EduTeamMember.id.desc())
        .first()
    )
    return int(row[0]) if row and row[0] else None


def resolve_soffice_from_registry() -> Optional[str]:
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


def convert_doc_to_docx(source: Path) -> tuple[Path, Path]:
    soffice = resolve_soffice_path()
    if not soffice:
        raise HTTPException(status_code=503, detail="在线预览转换服务不可用")
    tmp_dir = Path(tempfile.mkdtemp())
    result = subprocess.run(
        [soffice, "--headless", "--convert-to", "docx", "--outdir", str(tmp_dir), str(source)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    if result.returncode != 0:
        raise HTTPException(status_code=500, detail="在线预览转换失败")
    docx_path = tmp_dir / f"{source.stem}.docx"
    if not docx_path.exists():
        raise HTTPException(status_code=500, detail="在线预览转换失败")
    return docx_path, tmp_dir


# ==================== API接口 ====================
async def save_work_file(upload_file: UploadFile, prefix: str) -> Optional[str]:
    """保存作品文件到uploads/works目录"""
    if not upload_file:
        return None
    
    # 验证文件扩展名
    if not validate_file_extension(upload_file.filename):
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: {upload_file.filename}")
    
    try:
        content = await upload_file.read()
        if len(content) > MAX_FILE_SIZE:
            return None
    except Exception:
        return None

    # 按年月创建目录
    now = datetime.now()
    sub_dir = WORKS_DIR / str(now.year) / f"{now.month:02d}"
    sub_dir.mkdir(parents=True, exist_ok=True)

    # 生成唯一文件名
    unique_id = str(uuid.uuid4())[:8]
    ext = Path(upload_file.filename).suffix if upload_file.filename else ""
    file_name = f"{unique_id}_{prefix}{ext}"
    file_path = sub_dir / file_name
    rel_under_works = str(file_path.relative_to(WORKS_DIR)).replace("\\", "/")
    cos_key = f"works/{rel_under_works}"

    try:
        if cos_uploader.enabled:
            success, url, err = upload_bytes_to_cos(content, cos_key)
            if not success:
                raise HTTPException(status_code=400, detail=err or "COS上传失败")
            return url
        file_path.write_bytes(content)
        return str(file_path.relative_to(BASE_DIR))
    except Exception:
        return None


@router.post("/upload")
async def upload_resource(
    class_id: Optional[int] = Form(None),
    title: str = Form(...),
    team_members: Optional[str] = Form(None),
    work_type: Optional[str] = Form(None),
    team_id: Optional[int] = Form(None),
    category: str = Form("NORMAL"),
    practice_tag: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    file: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生上传项目作品与资料（单文件兼容模式）"""
    effective_class_id = class_id
    if effective_class_id is None:
        if current_user.role == "STUDENT":
            class_student = db.query(EduClassStudent).filter(
                EduClassStudent.student_id == current_user.id
            ).order_by(EduClassStudent.class_id.desc()).first()
            if not class_student:
                raise HTTPException(status_code=400, detail="未找到所属班级")
            effective_class_id = int(class_student.class_id)
        else:
            raise HTTPException(status_code=400, detail="class_id 必填")
    file_url = None

    if file:
        if not validate_file_extension(file.filename):
            raise HTTPException(status_code=400, detail="不支持的文件类型，仅允许上传文档、图片、视频、代码等常规文件")
        upload_dir = Path(UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = upload_dir / f"{datetime.now().timestamp()}_{file.filename}"
        await file.seek(0)
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="文件大小超过限制")
        if cos_uploader.enabled:
            safe_name = (file.filename or "upload").replace("\\", "/").split("/")[-1]
            now = datetime.now()
            cos_key = f"resources/{now.year}/{now.month:02d}/{uuid.uuid4().hex[:8]}_{safe_name}"
            success, url, err = upload_bytes_to_cos(content, cos_key)
            if not success:
                raise HTTPException(status_code=400, detail=err or "COS上传失败")
            file_url = url
        else:
            file_path.write_bytes(content)
            file_url = str(file_path)

    last_id_row = db.query(ResProjectWork.id).order_by(ResProjectWork.id.desc()).first()
    next_id = (last_id_row[0] if last_id_row else 0) + 1

    normalized_team_members = (team_members or "").strip() or None
    normalized_work_type = normalize_work_type(work_type)
    final_work_type = normalized_work_type or ("TEAM" if normalized_team_members else "INDIVIDUAL")
    final_team_id = None

    if current_user.role == "STUDENT":
        class_student = db.query(EduClassStudent).filter(
            EduClassStudent.class_id == effective_class_id,
            EduClassStudent.student_id == current_user.id
        ).first()
        if not class_student:
            raise HTTPException(status_code=403, detail="无权限")

        if final_work_type == "TEAM":
            if team_id:
                member = db.query(EduTeamMember).join(EduTeam, EduTeam.id == EduTeamMember.team_id).filter(
                    EduTeamMember.team_id == team_id,
                    EduTeam.class_id == effective_class_id,
                    EduTeamMember.student_id == current_user.id
                ).first()
                if not member:
                    raise HTTPException(status_code=400, detail="team_id 无效或你不属于该团队")
                final_team_id = int(team_id)
            else:
                final_team_id = infer_student_team_id(db, effective_class_id, current_user.id)

    resource = ResProjectWork(
        id=next_id,
        uploader_id=current_user.id,
        class_id=effective_class_id,
        title=title,
        team_members=normalized_team_members,
        work_type=final_work_type,
        team_id=final_team_id,
        file_url=file_url,
        category=category,
        practice_tag=practice_tag,
        description=description,
        audit_status="PENDING",
        is_downloadable=(category != "INTRO_A"),  # 导论A作品不可下载
        upload_mode="STUDENT"
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)

    return {"id": resource.id, "message": "上传成功，等待审核"}


@router.post("/upload-multiple")
async def upload_resource_multiple(
    class_id: int = Form(...),
    title: str = Form(...),
    team_members: Optional[str] = Form(None),
    work_type: Optional[str] = Form(None),
    team_id: Optional[int] = Form(None),
    category: str = Form("NORMAL"),
    practice_tag: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    upload_mode: Optional[str] = Form("STUDENT"),
    resource_type: Optional[str] = Form(None),
    audit_status: Optional[str] = Form("PENDING"),
    # 多文件上传
    ppt_file: UploadFile = File(None),
    doc_file: UploadFile = File(None),
    video_file: UploadFile = File(None),
    image_files: Optional[str] = Form(None),  # JSON格式传递
    code_file: UploadFile = File(None),
    other_files_json: Optional[str] = Form(None),  # JSON格式
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """学生上传项目作品（多文件模式）"""
    # 保存各个文件
    ppt_url = await save_work_file(ppt_file, "ppt")
    doc_url = await save_work_file(doc_file, "doc")
    video_url = await save_work_file(video_file, "video")
    code_url = await save_work_file(code_file, "code")

    # 处理图片（支持多张）
    image_urls_list = []
    if image_files:
        try:
            image_list = json.loads(image_files)
            for i, img_data in enumerate(image_list):
                # img_data 是 base64 编码的图片
                import base64
                img_bytes = base64.b64decode(img_data)
                now = datetime.now()
                if cos_uploader.enabled:
                    cos_key = f"works/{now.year}/{now.month:02d}/{uuid.uuid4().hex[:8]}_img_{i}.jpg"
                    success, url, err = upload_bytes_to_cos(img_bytes, cos_key)
                    if success and url:
                        image_urls_list.append(url)
                else:
                    sub_dir = WORKS_DIR / str(now.year) / f"{now.month:02d}"
                    sub_dir.mkdir(parents=True, exist_ok=True)
                    img_path = sub_dir / f"{uuid.uuid4().hex[:8]}_img_{i}.jpg"
                    img_path.write_bytes(img_bytes)
                    image_urls_list.append(str(img_path.relative_to(BASE_DIR)))
        except Exception:
            pass

    image_urls = ",".join(image_urls_list) if image_urls_list else None

    last_id_row = db.query(ResProjectWork.id).order_by(ResProjectWork.id.desc()).first()
    next_id = (last_id_row[0] if last_id_row else 0) + 1

    normalized_team_members = (team_members or "").strip() or None
    normalized_work_type = normalize_work_type(work_type)
    final_work_type = normalized_work_type or ("TEAM" if normalized_team_members else "INDIVIDUAL")
    final_team_id = None

    if current_user.role == "STUDENT":
        class_student = db.query(EduClassStudent).filter(
            EduClassStudent.class_id == class_id,
            EduClassStudent.student_id == current_user.id
        ).first()
        if not class_student:
            raise HTTPException(status_code=403, detail="无权限")

        if final_work_type == "TEAM":
            if team_id:
                member = db.query(EduTeamMember).join(EduTeam, EduTeam.id == EduTeamMember.team_id).filter(
                    EduTeamMember.team_id == team_id,
                    EduTeam.class_id == class_id,
                    EduTeamMember.student_id == current_user.id
                ).first()
                if not member:
                    raise HTTPException(status_code=400, detail="team_id 无效或你不属于该团队")
                final_team_id = int(team_id)
            else:
                final_team_id = infer_student_team_id(db, class_id, current_user.id)

    resource = ResProjectWork(
        id=next_id,
        uploader_id=current_user.id,
        class_id=class_id,
        title=title,
        team_members=normalized_team_members,
        work_type=final_work_type,
        team_id=final_team_id,
        ppt_url=ppt_url,
        doc_url=doc_url,
        video_url=video_url,
        image_urls=image_urls,
        code_url=code_url,
        description=description,
        category=category,
        practice_tag=practice_tag,
        audit_status=audit_status or "PENDING",
        is_downloadable=(category != "INTRO_A"),
        upload_mode=upload_mode or "STUDENT",
        resource_type=resource_type
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)

    return {"id": resource.id, "message": "上传成功，等待审核"}


@router.post("/upload-by-url")
async def create_resource_by_url(
    class_id: Optional[int] = Form(None),
    title: str = Form(...),
    team_members: Optional[str] = Form(None),
    work_type: Optional[str] = Form(None),
    team_id: Optional[int] = Form(None),
    category: str = Form("NORMAL"),
    practice_tag: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    upload_mode: Optional[str] = Form("STUDENT"),
    resource_type: Optional[str] = Form(None),
    audit_status: Optional[str] = Form("PENDING"),
    file_url: Optional[str] = Form(None),
    ppt_url: Optional[str] = Form(None),
    doc_url: Optional[str] = Form(None),
    video_url: Optional[str] = Form(None),
    image_urls: Optional[str] = Form(None),
    code_url: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """通过COS URL创建资源（前端直传COS后调用此接口）"""
    effective_class_id = class_id
    if effective_class_id is None:
        if current_user.role == "STUDENT":
            class_student = db.query(EduClassStudent).filter(
                EduClassStudent.student_id == current_user.id
            ).order_by(EduClassStudent.class_id.desc()).first()
            if not class_student:
                raise HTTPException(status_code=400, detail="未找到所属班级")
            effective_class_id = int(class_student.class_id)
        else:
            raise HTTPException(status_code=400, detail="class_id 必填")

    normalized_team_members = (team_members or "").strip() or None
    normalized_work_type = normalize_work_type(work_type)
    final_work_type = normalized_work_type or ("TEAM" if normalized_team_members else "INDIVIDUAL")
    final_team_id = None

    if current_user.role == "STUDENT":
        class_student = db.query(EduClassStudent).filter(
            EduClassStudent.class_id == effective_class_id,
            EduClassStudent.student_id == current_user.id
        ).first()
        if not class_student:
            raise HTTPException(status_code=403, detail="无权限")

        if final_work_type == "TEAM":
            if team_id:
                member = db.query(EduTeamMember).join(EduTeam, EduTeam.id == EduTeamMember.team_id).filter(
                    EduTeamMember.team_id == team_id,
                    EduTeam.class_id == effective_class_id,
                    EduTeamMember.student_id == current_user.id
                ).first()
                if not member:
                    raise HTTPException(status_code=400, detail="team_id 无效或你不属于该团队")
                final_team_id = int(team_id)
            else:
                final_team_id = infer_student_team_id(db, effective_class_id, current_user.id)

    last_id_row = db.query(ResProjectWork.id).order_by(ResProjectWork.id.desc()).first()
    next_id = (last_id_row[0] if last_id_row else 0) + 1

    resource = ResProjectWork(
        id=next_id,
        uploader_id=current_user.id,
        class_id=effective_class_id,
        title=title,
        team_members=normalized_team_members,
        work_type=final_work_type,
        team_id=final_team_id,
        file_url=file_url,
        ppt_url=ppt_url,
        doc_url=doc_url,
        video_url=video_url,
        image_urls=image_urls,
        code_url=code_url,
        description=description,
        category=category,
        practice_tag=practice_tag,
        audit_status=audit_status or "PENDING",
        is_downloadable=(category != "INTRO_A"),
        upload_mode=upload_mode or "STUDENT",
        resource_type=resource_type
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)

    return {"id": resource.id, "message": "上传成功，等待审核"}


@router.post("/batch-import")
async def batch_import_resources(
    class_id: int = Form(...),
    works_json: str = Form(...),  # JSON数组格式的作品信息
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """老师批量导入历史作品（补登阶段使用）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    try:
        works_data = json.loads(works_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="JSON格式错误")

    if not isinstance(works_data, list):
        raise HTTPException(status_code=400, detail="数据格式应为作品数组")

    created_ids = []
    errors = []

    for idx, work in enumerate(works_data):
        try:
            last_id_row = db.query(ResProjectWork.id).order_by(ResProjectWork.id.desc()).first()
            next_id = (last_id_row[0] if last_id_row else 0) + 1

            resource = ResProjectWork(
                id=next_id,
                uploader_id=current_user.id,
                class_id=class_id,
                title=work.get("title", f"作品{idx+1}"),
                team_members=work.get("team_members"),
                description=work.get("description"),
                category=work.get("category", "INTRO_A"),
                audit_status="APPROVED",  # 补登作品直接通过审核
                is_downloadable=work.get("is_downloadable", True),
                upload_mode="TEACHER"
            )
            db.add(resource)
            db.flush()  # 获取ID
            created_ids.append(resource.id)
        except Exception as e:
            errors.append(f"第{idx+1}个作品导入失败: {str(e)}")

    db.commit()

    return {
        "message": f"成功导入 {len(created_ids)} 个作品",
        "created_ids": created_ids,
        "errors": errors
    }


@router.get("", response_model=List[ResourceResponse])
def get_resources(
    class_id: Optional[int] = None,
    category: Optional[str] = None,
    resource_type: Optional[str] = None,
    upload_mode: Optional[str] = None,
    search: Optional[str] = None,
    teacher_search: Optional[str] = None,
    audit_status: Optional[str] = None,
    is_archived: Optional[bool] = None,
    work_type: Optional[str] = None,
    mine_only: bool = False,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """拉取大厅资料列表"""
    query = db.query(ResProjectWork)

    if mine_only:
        if not current_user:
            raise HTTPException(status_code=401, detail="未登录")
        query = query.filter(ResProjectWork.uploader_id == current_user.id)
        # 学生只能看自己班级的资源
        if current_user.role == "STUDENT":
            class_students = db.query(EduClassStudent).filter(EduClassStudent.student_id == current_user.id).all()
            student_class_ids = [cs.class_id for cs in class_students]
            if student_class_ids:
                query = query.filter(ResProjectWork.class_id.in_(student_class_ids))
            else:
                query = query.filter(ResProjectWork.id == 0)
    else:
        # 未登录或学生只能看已审核的资源
        if not current_user or current_user.role == "STUDENT":
            query = query.filter(ResProjectWork.audit_status == "APPROVED")
            # 学生只能看自己班级的资源
            if current_user and current_user.role == "STUDENT":
                class_students = db.query(EduClassStudent).filter(EduClassStudent.student_id == current_user.id).all()
                student_class_ids = [cs.class_id for cs in class_students]
                if student_class_ids:
                    query = query.filter(ResProjectWork.class_id.in_(student_class_ids))
                else:
                    query = query.filter(ResProjectWork.id == 0)
        # 教师只能看自己授课班级的资源
        elif current_user and current_user.role == "TEACHER":
            teacher_classes = db.query(EduClass).filter(EduClass.teacher_id == current_user.id).all()
            teacher_class_ids = [c.id for c in teacher_classes]
            if teacher_class_ids:
                query = query.filter(ResProjectWork.class_id.in_(teacher_class_ids))
            else:
                query = query.filter(ResProjectWork.id == 0)

    if audit_status:
        if not current_user or current_user.role == "STUDENT":
            raise HTTPException(status_code=403, detail="权限不足")
        query = query.filter(ResProjectWork.audit_status == audit_status)

    if teacher_search:
        if not current_user or current_user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="权限不足")
        keyword = str(teacher_search).strip()
        if keyword:
            teacher_rows = (
                db.query(SysUser.id)
                .filter(SysUser.role == "TEACHER")
                .filter(
                    or_(
                        SysUser.real_name.ilike(f"%{keyword}%"),
                        SysUser.username.ilike(f"%{keyword}%"),
                        SysUser.teacher_id.ilike(f"%{keyword}%")
                    )
                )
                .all()
            )
            teacher_ids = [r[0] for r in teacher_rows]
            if teacher_ids:
                class_rows = db.query(EduClass.id).filter(EduClass.teacher_id.in_(teacher_ids)).all()
                class_ids = [r[0] for r in class_rows]
                if class_ids:
                    query = query.filter(ResProjectWork.class_id.in_(class_ids))
                else:
                    query = query.filter(ResProjectWork.id == 0)
            else:
                query = query.filter(ResProjectWork.id == 0)

    if class_id:
        query = query.filter(ResProjectWork.class_id == class_id)
    if category:
        query = query.filter(ResProjectWork.category == category)
    if resource_type:
        query = query.filter(ResProjectWork.resource_type == resource_type)
    if upload_mode:
        query = query.filter(ResProjectWork.upload_mode == upload_mode)
    if search:
        query = query.filter(ResProjectWork.title.contains(search))
    if is_archived is not None:
        query = query.filter(ResProjectWork.is_archived == is_archived)
    if work_type:
        query = query.filter(ResProjectWork.work_type == work_type)

    total = query.count()
    resources = query.order_by(ResProjectWork.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    result = []
    for res in resources:
        uploader = db.query(SysUser).filter(SysUser.id == res.uploader_id).first()
        result.append(ResourceResponse(
            id=res.id,
            uploader_name=uploader.real_name if uploader else "未知",
            title=res.title,
            team_members=res.team_members,
            category=res.category or "NORMAL",
            practice_tag=res.practice_tag,
            audit_status=res.audit_status or "PENDING",
            is_downloadable=res.is_downloadable if res.is_downloadable is not None else True,
            created_at=res.created_at,
            file_url=res.file_url,
            ppt_url=res.ppt_url,
            doc_url=res.doc_url,
            video_url=res.video_url,
            image_urls=res.image_urls,
            code_url=res.code_url,
            other_files=res.other_files,
            description=res.description,
            upload_mode=res.upload_mode,
            resource_type=res.resource_type,
            work_type=res.work_type or "INDIVIDUAL",
            team_id=res.team_id,
            is_archived=res.is_archived or False,
            archive_time=res.archive_time,
            archive_semester=res.archive_semester
        ))

    return result


@router.put("/{resource_id}/audit")
async def audit_resource(
    resource_id: int,
    audit_data: AuditRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """教师审核资源资料，或教师公布/取消公布自己的资源"""
    # 允许：1. 教师/管理员审核任意资源；2. 教师修改自己上传的资源的审核状态（公布/取消公布）
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    resource = db.query(ResProjectWork).filter(ResProjectWork.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    # 如果不是管理员/教师角色，不允许操作
    # 教师可以修改自己上传的资源的审核状态
    if current_user.role not in ["ADMIN"]:
        if resource.uploader_id != current_user.id:
            raise HTTPException(status_code=403, detail="权限不足，只能修改自己上传的资源")

    old_status = resource.audit_status
    resource.audit_status = audit_data.audit_status
    db.commit()

    # 实时推送 - 通知上传者审核结果
    if old_status != audit_data.audit_status:
        await socket_service.notify_user(
            resource.uploader_id,
            socket_service.socket_events.WORK_AUDITED,
            socket_service.event_payloads.work_audited(
                resource.id,
                audit_data.audit_status,
                resource.title,
                resource.uploader_id,
                resource.class_id
            )
        )

        # 添加通知记录
        if audit_data.audit_status == "APPROVED":
            await NotificationService.notify_work_approved(
                db, resource.id, resource.uploader_id, resource.title
            )
        elif audit_data.audit_status == "REJECTED":
            await NotificationService.notify_work_rejected(
                db, resource.id, resource.uploader_id, resource.title, audit_data.reject_reason
            )

    return {"message": f"资源已{ '通过' if audit_data.audit_status == 'APPROVED' else '驳回' }审核"}


@router.delete("/{resource_id}")
def delete_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除资源（仅上传者本人可删除）"""
    resource = db.query(ResProjectWork).filter(ResProjectWork.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    is_owner = resource.uploader_id == current_user.id
    if current_user.role == "ADMIN":
        pass
    elif current_user.role == "TEACHER":
        if not is_owner:
            edu_class = db.query(EduClass).filter(EduClass.id == resource.class_id).first()
            if not edu_class or edu_class.teacher_id != current_user.id:
                raise HTTPException(status_code=403, detail="权限不足")
    else:
        if not is_owner:
            raise HTTPException(status_code=403, detail="权限不足")

    db.delete(resource)
    db.commit()

    return {"message": "资源删除成功"}


@router.get("/{resource_id}/download")
def download_resource(
    resource_id: int,
    token: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """下载资源文件"""
    if not current_user and token:
        current_user = resolve_user_from_token(db, token)

    resource = db.query(ResProjectWork).filter(ResProjectWork.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    # 检查权限：上传者本人或管理员可以下载，或者资源标记为可下载
    is_owner = current_user and resource.uploader_id == current_user.id
    is_admin = current_user and current_user.role in ["ADMIN", "TEACHER"]

    if not resource.is_downloadable and not is_owner and not is_admin:
        raise HTTPException(status_code=403, detail="该资源禁止下载，仅支持在线预览")

    # 优先使用 file_url，然后尝试 ppt_url, doc_url, video_url
    file_url = resource.file_url or resource.ppt_url or resource.doc_url or resource.video_url

    if not file_url:
        raise HTTPException(status_code=404, detail="文件不存在")

    raw_url = str(file_url or "")
    if raw_url.lower().startswith("http://") or raw_url.lower().startswith("https://"):
        return RedirectResponse(url=raw_url)

    file_path = resolve_file_path(raw_url)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    media_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    return FileResponse(
        file_path,
        media_type=media_type,
        headers={"Content-Disposition": build_content_disposition(file_path.name, "attachment")}
    )


@router.get("/{resource_id}/preview")
def preview_resource(
    resource_id: int,
    token: Optional[str] = Query(None),
    format: Optional[str] = Query(None),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取资源预览地址（供受限作品在线看）"""
    if not current_user and token:
        current_user = resolve_user_from_token(db, token)
    if background_tasks is None:
        background_tasks = BackgroundTasks()

    resource = db.query(ResProjectWork).filter(ResProjectWork.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    file_url = resource.file_url or resource.ppt_url or resource.doc_url or resource.video_url
    if not file_url:
        raise HTTPException(status_code=404, detail="文件不存在")

    raw_url = str(file_url or "")
    if raw_url.lower().startswith("http://") or raw_url.lower().startswith("https://"):
        return RedirectResponse(url=raw_url)

    file_path = resolve_file_path(raw_url)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    if file_path.suffix.lower() == ".doc" and format == "docx":
        docx_path, tmp_dir = convert_doc_to_docx(file_path)
        background_tasks.add_task(shutil.rmtree, tmp_dir, ignore_errors=True)
        return FileResponse(
            docx_path,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": build_content_disposition(docx_path.name, "inline")}
        )

    media_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    return FileResponse(
        file_path,
        media_type=media_type,
        headers={"Content-Disposition": build_content_disposition(file_path.name, "inline")}
    )


@router.get("/file")
def serve_file(
    path: str = Query(...),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """通用文件服务接口，用于访问上传的作品文件"""
    raw_path = str(path or "")
    if raw_path.lower().startswith("http://") or raw_path.lower().startswith("https://"):
        return RedirectResponse(url=raw_path)

    file_path = resolve_file_path(raw_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    # 根据文件类型确定content-type
    media_type = mimetypes.guess_type(file_path.name)[0]

    # 视频和图片使用流式传输
    if file_path.suffix.lower() in ['.mp4', '.webm', '.ogg', '.mov']:
        return FileResponse(
            file_path,
            media_type=media_type or "video/mp4",
            headers={"Accept-Ranges": "bytes"}
        )

    return FileResponse(
        file_path,
        media_type=media_type or "application/octet-stream"
    )
