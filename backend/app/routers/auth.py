from datetime import datetime, timedelta
from typing import Optional
import logging
import os
from fastapi import APIRouter, Depends, HTTPException, status, Header, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.models.models import SysUser, EduSemester, EduCourse, EduClass, EduClassStudent, get_db
from backend.app.config import SECRET_KEY, ALGORITHM

router = APIRouter(prefix="/api/v1", tags=["认证与用户"])
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")
oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)
logger = logging.getLogger("uvicorn.error")


# ==================== Pydantic Models ====================
class UserResponse(BaseModel):
    student_id: Optional[str] = None  # 学号
    teacher_id: Optional[str] = None  # 工号
    class_id: Optional[int] = None   # 所属班级
    
    id: int
    username: str
    real_name: str
    role: str
    phone: Optional[str] = None
    email: Optional[str] = None
    college: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class UserUpdateRequest(BaseModel):
    student_id: Optional[str] = None
    teacher_id: Optional[str] = None
    class_id: Optional[int] = None
    real_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    college: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str


class LoginRequest(BaseModel):
    username: str
    password: str


class BootstrapAdminRequest(BaseModel):
    username: str
    password: str
    real_name: Optional[str] = None


# ==================== 工具函数 ====================
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=60 * 24)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def normalize_bind_value(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def ensure_student_binding_unique(
    db: Session,
    student_id: Optional[str],
    real_name: Optional[str],
    class_id: Optional[int],
    college: Optional[str],
    exclude_user_id: Optional[int] = None
):
    sid = normalize_bind_value(student_id)
    name = normalize_bind_value(real_name)
    col = normalize_bind_value(college)
    if sid:
        query = db.query(SysUser).filter(SysUser.student_id == sid)
        if exclude_user_id:
            query = query.filter(SysUser.id != exclude_user_id)
        if query.first():
            raise HTTPException(status_code=400, detail="学号已绑定到其他账号")
    if name and class_id and col:
        query = db.query(SysUser).filter(
            SysUser.real_name == name,
            SysUser.class_id == class_id,
            SysUser.college == col
        )
        if exclude_user_id:
            query = query.filter(SysUser.id != exclude_user_id)
        if query.first():
            raise HTTPException(status_code=400, detail="姓名+班级+学院已绑定到其他账号")


def ensure_teacher_binding_unique(
    db: Session,
    teacher_id: Optional[str],
    real_name: Optional[str],
    college: Optional[str],
    exclude_user_id: Optional[int] = None
):
    tid = normalize_bind_value(teacher_id)
    name = normalize_bind_value(real_name)
    col = normalize_bind_value(college)
    if tid:
        query = db.query(SysUser).filter(SysUser.teacher_id == tid)
        if exclude_user_id:
            query = query.filter(SysUser.id != exclude_user_id)
        if query.first():
            raise HTTPException(status_code=400, detail="工号已绑定到其他账号")
    if name and col:
        query = db.query(SysUser).filter(
            SysUser.real_name == name,
            SysUser.college == col,
            SysUser.role == "TEACHER"
        )
        if exclude_user_id:
            query = query.filter(SysUser.id != exclude_user_id)
        if query.first():
            raise HTTPException(status_code=400, detail="姓名+学院已绑定到其他老师账号")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> SysUser:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(SysUser).filter(SysUser.username == username).first()
    if user is None:
        raise credentials_exception
    return user


def get_current_user_optional(token: Optional[str] = Depends(oauth2_scheme_optional), db: Session = Depends(get_db)) -> Optional[SysUser]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if not username:
            return None
    except JWTError:
        return None

    return db.query(SysUser).filter(SysUser.username == username).first()


# ==================== API接口 ====================
@router.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """用户登录接口"""
    user = db.query(SysUser).filter(SysUser.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        if not user:
            logger.warning("登录失败：用户不存在 username=%s", form_data.username)
        else:
            logger.warning("登录失败：密码错误 username=%s role=%s", user.username, user.role)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/auth/test-login")
def test_login(role: str, db: Session = Depends(get_db)):
    """测试用一键登录接口"""
    user = db.query(SysUser).filter(SysUser.role == role.upper()).first()
    if not user:
        raise HTTPException(status_code=404, detail=f"角色 {role} 不存在")
    access_token = create_access_token(data={"sub": user.username})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "real_name": user.real_name,
            "role": user.role
        }
    }


@router.get("/auth/test-users")
def get_test_users(db: Session = Depends(get_db)):
    """获取测试用户列表"""
    users = db.query(SysUser).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "real_name": u.real_name,
            "role": u.role
        }
        for u in users
    ]


@router.post("/auth/bootstrap-admin")
def bootstrap_admin(
    payload: BootstrapAdminRequest,
    request: Request,
    x_bootstrap_token: Optional[str] = Header(default=None, alias="X-Bootstrap-Token"),
    db: Session = Depends(get_db),
):
    env = os.getenv("ENV", "development").lower()
    if env == "production":
        raise HTTPException(status_code=404, detail="Not Found")

    existing_admin = db.query(SysUser).filter(SysUser.role == "ADMIN").count()
    if existing_admin > 0:
        raise HTTPException(status_code=403, detail="管理员已存在，禁止引导创建管理员")

    required_token = (os.getenv("BOOTSTRAP_TOKEN") or "").strip()
    if required_token and x_bootstrap_token != required_token:
        raise HTTPException(status_code=403, detail="引导令牌无效")

    username = (payload.username or "").strip()
    password = payload.password or ""
    real_name = (payload.real_name or "").strip() or username

    if not username:
        raise HTTPException(status_code=400, detail="用户名不能为空")
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="密码长度不能少于8位")

    admin = SysUser(
        username=username,
        real_name=real_name,
        password_hash=get_password_hash(password),
        role="ADMIN"
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)

    logger.warning("已引导创建管理员账号 username=%s ip=%s", admin.username, getattr(request.client, "host", "unknown"))
    return {"message": "管理员创建成功", "id": admin.id, "username": admin.username}


@router.post("/auth/logout")
def logout(current_user: SysUser = Depends(get_current_user)):
    """用户登出"""
    return {"message": "登出成功"}


@router.get("/users/me", response_model=UserResponse)
def get_current_user_info(current_user: SysUser = Depends(get_current_user)):
    """获取当前用户信息"""
    return current_user


@router.put("/users/me", response_model=UserResponse)
def update_current_user_info(
    update_data: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新当前用户个人信息"""
    if current_user.role != "ADMIN":
        if update_data.real_name is not None and normalize_bind_value(update_data.real_name) != normalize_bind_value(current_user.real_name):
            raise HTTPException(status_code=403, detail="姓名为绑定信息，不可修改")
        if update_data.student_id is not None and normalize_bind_value(update_data.student_id) != normalize_bind_value(current_user.student_id):
            raise HTTPException(status_code=403, detail="学号为绑定信息，不可修改")
        if update_data.teacher_id is not None and normalize_bind_value(update_data.teacher_id) != normalize_bind_value(current_user.teacher_id):
            raise HTTPException(status_code=403, detail="工号为绑定信息，不可修改")
        if update_data.class_id is not None and update_data.class_id != current_user.class_id:
            raise HTTPException(status_code=403, detail="班级为绑定信息，不可修改")
        if update_data.college is not None and normalize_bind_value(update_data.college) != normalize_bind_value(current_user.college):
            raise HTTPException(status_code=403, detail="学院为绑定信息，不可修改")

    if current_user.role == "ADMIN":
        if update_data.student_id is not None or update_data.real_name is not None or update_data.class_id is not None or update_data.college is not None:
            ensure_student_binding_unique(
                db,
                update_data.student_id or current_user.student_id,
                update_data.real_name or current_user.real_name,
                update_data.class_id if update_data.class_id is not None else current_user.class_id,
                update_data.college or current_user.college,
                exclude_user_id=current_user.id
            )
        if update_data.teacher_id is not None or update_data.real_name is not None or update_data.college is not None:
            ensure_teacher_binding_unique(
                db,
                update_data.teacher_id or current_user.teacher_id,
                update_data.real_name or current_user.real_name,
                update_data.college or current_user.college,
                exclude_user_id=current_user.id
            )

    if update_data.real_name is not None:
        current_user.real_name = update_data.real_name
    if update_data.phone is not None:
        current_user.phone = update_data.phone
    if update_data.email is not None:
        current_user.email = update_data.email
    if update_data.college is not None:
        current_user.college = update_data.college
    if update_data.bio is not None:
        current_user.bio = update_data.bio
    if update_data.student_id is not None:
        current_user.student_id = update_data.student_id
    if update_data.teacher_id is not None:
        current_user.teacher_id = update_data.teacher_id
    if update_data.class_id is not None:
        current_user.class_id = update_data.class_id
    if update_data.avatar_url is not None:
        current_user.avatar_url = update_data.avatar_url

    db.commit()
    db.refresh(current_user)
    return current_user


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


@router.post("/users/me/change-password")
def change_password(
    password_data: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """修改当前用户密码"""
    if not verify_password(password_data.old_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="原密码错误")
    
    if len(password_data.new_password) < 6:
        raise HTTPException(status_code=400, detail="新密码长度不能少于6位")
    
    current_user.password_hash = get_password_hash(password_data.new_password)
    db.commit()
    
    return {"message": "密码修改成功"}


# ==================== 教学组织接口 ====================
@router.get("/semesters")
def get_semesters(db: Session = Depends(get_db), current_user: SysUser = Depends(get_current_user)):
    """获取学期列表"""
    semesters = db.query(EduSemester).all()
    current_semester = db.query(EduSemester).filter(EduSemester.is_current == True).first()
    return {
        "items": [{"id": s.id, "name": s.name, "is_current": s.is_current} for s in semesters],
        "current_id": current_semester.id if current_semester else None
    }


@router.get("/courses")
def get_courses(semester_id: Optional[int] = None, db: Session = Depends(get_db), current_user: SysUser = Depends(get_current_user)):
    """获取当前用户名下的课程"""
    if current_user.role == "TEACHER":
        classes = db.query(EduClass).filter(EduClass.teacher_id == current_user.id).all()
    elif current_user.role == "STUDENT":
        class_students = db.query(EduClassStudent).filter(EduClassStudent.student_id == current_user.id).all()
        class_ids = [cs.class_id for cs in class_students]
        classes = db.query(EduClass).filter(EduClass.id.in_(class_ids)).all() if class_ids else []
    else:
        classes = db.query(EduClass).all()

    result = []
    for cls in classes:
        course = db.query(EduCourse).filter(EduCourse.id == cls.course_id).first()
        semester = db.query(EduSemester).filter(EduSemester.id == cls.semester_id).first()
        if course:
            result.append({
                "id": cls.id,
                "class_name": cls.name,
                "course_name": course.name,
                "semester_name": semester.name if semester else ""
            })
    return {"items": result}


class CourseCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    cover_url: Optional[str] = None


@router.post("/courses")
def create_course(
    course_data: CourseCreateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    name = (course_data.name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="课程名称不能为空")

    existing = db.query(EduCourse).filter(EduCourse.name == name).first()
    if existing:
        return {"id": existing.id, "name": existing.name, "description": existing.description, "cover_url": existing.cover_url}

    is_sqlite = getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"
    course = EduCourse(
        name=name,
        description=course_data.description,
        cover_url=course_data.cover_url
    )
    if is_sqlite:
        last_id = db.query(EduCourse.id).order_by(EduCourse.id.desc()).first()
        course.id = int((last_id[0] if last_id else 0) + 1)
    db.add(course)
    db.commit()
    db.refresh(course)
    return {"id": course.id, "name": course.name, "description": course.description, "cover_url": course.cover_url}


class CourseUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    cover_url: Optional[str] = None


@router.put("/courses/{course_id}")
def update_course(
    course_id: int,
    course_data: CourseUpdateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    course = db.query(EduCourse).filter(EduCourse.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    if course_data.name is not None:
        name = course_data.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="课程名称不能为空")
        course.name = name
    if course_data.description is not None:
        course.description = course_data.description
    if course_data.cover_url is not None:
        course.cover_url = course_data.cover_url

    db.commit()
    db.refresh(course)
    return {"id": course.id, "name": course.name, "description": course.description, "cover_url": course.cover_url}


@router.delete("/courses/{course_id}")
def delete_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="权限不足")

    course = db.query(EduCourse).filter(EduCourse.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    db.delete(course)
    db.commit()
    return {"message": "删除成功"}


class ClassCreateRequest(BaseModel):
    course_id: int
    semester_id: int
    name: str
    teacher_id: Optional[int] = None


@router.post("/classes")
def create_class(
    class_data: ClassCreateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    course = db.query(EduCourse).filter(EduCourse.id == class_data.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    semester = db.query(EduSemester).filter(EduSemester.id == class_data.semester_id).first()
    if not semester:
        raise HTTPException(status_code=404, detail="学期不存在")

    class_name = (class_data.name or "").strip()
    if not class_name:
        raise HTTPException(status_code=400, detail="班级名称不能为空")

    teacher_id = None
    if current_user.role == "TEACHER":
        teacher_id = current_user.id
    else:
        if class_data.teacher_id:
            teacher = db.query(SysUser).filter(SysUser.id == class_data.teacher_id).first()
            if not teacher or teacher.role != "TEACHER":
                raise HTTPException(status_code=400, detail="教师不存在")
            teacher_id = teacher.id

    existing = db.query(EduClass).filter(
        EduClass.course_id == class_data.course_id,
        EduClass.semester_id == class_data.semester_id,
        EduClass.name == class_name
    ).first()
    if existing:
        return {
            "id": existing.id,
            "course_id": existing.course_id,
            "semester_id": existing.semester_id,
            "teacher_id": existing.teacher_id,
            "name": existing.name
        }

    is_sqlite = getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"
    edu_class = EduClass(
        course_id=class_data.course_id,
        semester_id=class_data.semester_id,
        teacher_id=teacher_id,
        name=class_name
    )
    if is_sqlite:
        last_id = db.query(EduClass.id).order_by(EduClass.id.desc()).first()
        edu_class.id = int((last_id[0] if last_id else 0) + 1)
    db.add(edu_class)
    db.commit()
    db.refresh(edu_class)
    return {
        "id": edu_class.id,
        "course_id": edu_class.course_id,
        "semester_id": edu_class.semester_id,
        "teacher_id": edu_class.teacher_id,
        "name": edu_class.name
    }


@router.get("/courses/grouped")
def get_courses_grouped(db: Session = Depends(get_db), current_user: SysUser = Depends(get_current_user)):
    """获取按课程分组的班级列表"""
    if current_user.role == "TEACHER":
        classes = db.query(EduClass).filter(EduClass.teacher_id == current_user.id).all()
    elif current_user.role == "STUDENT":
        class_students = db.query(EduClassStudent).filter(EduClassStudent.student_id == current_user.id).all()
        class_ids = [cs.class_id for cs in class_students]
        classes = db.query(EduClass).filter(EduClass.id.in_(class_ids)).all() if class_ids else []
    else:
        classes = db.query(EduClass).all()

    course_map = {}
    for cls in classes:
        course = db.query(EduCourse).filter(EduCourse.id == cls.course_id).first()
        semester = db.query(EduSemester).filter(EduSemester.id == cls.semester_id).first()
        if not course:
            continue
        
        course_key = course.id
        if course_key not in course_map:
            course_map[course_key] = {
                "course_id": course.id,
                "course_name": course.name,
                "classes": []
            }
        course_map[course_key]["classes"].append({
            "id": cls.id,
            "class_name": cls.name,
            "semester_name": semester.name if semester else ""
        })
    
    return {"items": list(course_map.values())}


@router.get("/classes/{class_id}/students")
def get_class_students(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取指定班级下的学生名单"""
    edu_class = db.query(EduClass).filter(EduClass.id == class_id).first()
    if current_user:
        if not edu_class:
            raise HTTPException(status_code=404, detail="班级不存在")
        if current_user.role == "TEACHER" and edu_class.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权限")
        if current_user.role == "STUDENT":
            class_student = db.query(EduClassStudent).filter(
                EduClassStudent.class_id == class_id,
                EduClassStudent.student_id == current_user.id
            ).first()
            if not class_student:
                raise HTTPException(status_code=403, detail="无权限")

    class_students = db.query(EduClassStudent).filter(EduClassStudent.class_id == class_id).all()
    student_ids = [cs.student_id for cs in class_students]
    students = db.query(SysUser).filter(SysUser.id.in_(student_ids)).all() if student_ids else []
    if not current_user and not students:
        return {
            "items": [
                {"id": 1, "username": "2023123456", "real_name": "张小明", "college": "计算机学院", "phone": "13800138000", "email": "zhang@edu.com"},
                {"id": 2, "username": "2023123457", "real_name": "李小红", "college": "软件学院", "phone": "13800138001", "email": "li@edu.com"},
                {"id": 3, "username": "2023123458", "real_name": "王小强", "college": "人工智能学院", "phone": "13800138002", "email": "wang@edu.com"},
                {"id": 4, "username": "2023123459", "real_name": "赵小雨", "college": "数据科学学院", "phone": "13800138003", "email": "zhao@edu.com"},
                {"id": 5, "username": "2023123460", "real_name": "陈小林", "college": "计算机学院", "phone": "13800138004", "email": "chen@edu.com"}
            ]
        }
    return {
        "items": [{"id": s.id, "username": s.username, "real_name": s.real_name, "college": s.college, "phone": s.phone, "email": s.email} for s in students]
    }


class AddClassStudentRequest(BaseModel):
    username: str
    real_name: str
    student_id: Optional[str] = None
    password: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    college: Optional[str] = None


@router.post("/classes/{class_id}/students")
def add_class_student(
    class_id: int,
    user_data: AddClassStudentRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    edu_class = db.query(EduClass).filter(EduClass.id == class_id).first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在")
    if current_user.role == "TEACHER" and edu_class.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权限")

    student = db.query(SysUser).filter(SysUser.username == user_data.username).first()
    if student and student.role != "STUDENT":
        raise HTTPException(status_code=400, detail="用户角色不匹配")

    is_sqlite = getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"
    student_id = normalize_bind_value(user_data.student_id) or normalize_bind_value(user_data.username)

    ensure_student_binding_unique(
        db,
        student_id,
        user_data.real_name,
        class_id,
        user_data.college,
        exclude_user_id=student.id if student else None
    )

    if not student:
        # 默认密码：使用学号，必须提供学号
        if not student_id:
            raise HTTPException(status_code=400, detail="学号不能为空")
        pwd = user_data.password if user_data.password else student_id
        
        student = SysUser(
            username=user_data.username,
            real_name=user_data.real_name,
            password_hash=get_password_hash(pwd),
            role="STUDENT",
            phone=user_data.phone,
            email=user_data.email,
            college=user_data.college,
            student_id=student_id,
            class_id=class_id
        )
        if is_sqlite:
            last_id = db.query(SysUser.id).order_by(SysUser.id.desc()).first()
            student.id = int((last_id[0] if last_id else 0) + 1)
        db.add(student)
        db.commit()
        db.refresh(student)
    else:
        if student.student_id and student_id and student.student_id != student_id:
            raise HTTPException(status_code=400, detail="学号与已绑定信息不一致")
        if student.class_id and class_id and student.class_id != class_id:
            raise HTTPException(status_code=400, detail="班级与已绑定信息不一致")
        if user_data.real_name:
            student.real_name = user_data.real_name
        if user_data.phone is not None:
            student.phone = user_data.phone
        if user_data.email is not None:
            student.email = user_data.email
        if user_data.college is not None:
            student.college = user_data.college
        if not student.student_id:
            student.student_id = student_id
        if not student.class_id:
            student.class_id = class_id
        db.commit()
        db.refresh(student)

    exists = db.query(EduClassStudent).filter(
        EduClassStudent.class_id == class_id,
        EduClassStudent.student_id == student.id
    ).first()
    if not exists:
        enrollment = EduClassStudent(class_id=class_id, student_id=student.id)
        if is_sqlite:
            last_id = db.query(EduClassStudent.id).order_by(EduClassStudent.id.desc()).first()
            enrollment.id = int((last_id[0] if last_id else 0) + 1)
        db.add(enrollment)
        db.commit()

    return {"id": student.id, "username": student.username, "real_name": student.real_name, "class_id": class_id}


# ==================== 学生管理接口 ====================
class CreateUserRequest(BaseModel):
    student_id: Optional[str] = None  # 学号
    teacher_id: Optional[str] = None  # 工号
    class_id: Optional[int] = None   # 所属班级
    username: str
    real_name: str
    password: Optional[str] = None  # 默认使用username作为密码
    phone: Optional[str] = None
    email: Optional[str] = None
    college: Optional[str] = None


@router.post("/users/students")
def create_student(
    user_data: CreateUserRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """添加学生"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 学号+班级唯一绑定校验
    if user_data.student_id and user_data.class_id:
        ensure_student_binding_unique(
            db,
            user_data.student_id,
            user_data.real_name,
            user_data.class_id,
            user_data.college
        )

    existing = db.query(SysUser).filter(SysUser.username == user_data.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="学号已存在")

    # 默认密码：使用学号，必须提供学号
    if not user_data.student_id:
        raise HTTPException(status_code=400, detail="学号不能为空")
    pwd = user_data.password if user_data.password else user_data.student_id
    
    new_student = SysUser(
        username=user_data.username,
        real_name=user_data.real_name,
        password_hash=get_password_hash(pwd),
        role="STUDENT",
        phone=user_data.phone,
        email=user_data.email,
        college=user_data.college,
        student_id=user_data.student_id,
        class_id=user_data.class_id
    )
    is_sqlite = getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"
    if is_sqlite:
        last_id = db.query(SysUser.id).order_by(SysUser.id.desc()).first()
        new_student.id = int((last_id[0] if last_id else 0) + 1)
    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return {"id": new_student.id, "username": new_student.username, "real_name": new_student.real_name}


@router.put("/users/students/{user_id}")
def update_student(
    user_id: int,
    user_data: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """编辑学生信息"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    student = db.query(SysUser).filter(SysUser.id == user_id, SysUser.role == "STUDENT").first()
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")

    # 如果修改了绑定字段，需要校验唯一性
    new_student_id = user_data.student_id if user_data.student_id is not None else student.student_id
    new_class_id = user_data.class_id if user_data.class_id is not None else student.class_id
    new_real_name = user_data.real_name if user_data.real_name is not None else student.real_name
    new_college = user_data.college if user_data.college is not None else student.college

    if user_data.student_id is not None or user_data.class_id is not None or user_data.real_name is not None or user_data.college is not None:
        ensure_student_binding_unique(
            db,
            new_student_id,
            new_real_name,
            new_class_id,
            new_college,
            exclude_user_id=user_id
        )

    if user_data.real_name is not None:
        student.real_name = user_data.real_name
    if user_data.phone is not None:
        student.phone = user_data.phone
    if user_data.email is not None:
        student.email = user_data.email
    if user_data.student_id is not None:
        student.student_id = user_data.student_id
    if user_data.class_id is not None:
        student.class_id = user_data.class_id
    if user_data.college is not None:
        student.college = user_data.college

    db.commit()
    db.refresh(student)

    return {"id": student.id, "username": student.username, "real_name": student.real_name}


@router.delete("/users/students/{user_id}")
def delete_student(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除学生"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    student = db.query(SysUser).filter(SysUser.id == user_id, SysUser.role == "STUDENT").first()
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")

    # 删除班级关联
    db.query(EduClassStudent).filter(EduClassStudent.student_id == user_id).delete()

    db.delete(student)
    db.commit()

    return {"message": "删除成功"}


@router.post("/users/students/{user_id}/reset-password")
def reset_student_password(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """重置学生密码"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    student = db.query(SysUser).filter(SysUser.id == user_id, SysUser.role == "STUDENT").first()
    if not student:
        raise HTTPException(status_code=404, detail="学生不存在")

    new_pwd = student.student_id or student.username
    student.password_hash = get_password_hash(new_pwd)
    db.commit()

    return {"message": "密码已重置为学号"}


class BatchResetStudentPasswordRequest(BaseModel):
    user_ids: list[int] | None = None
    class_id: int | None = None


@router.post("/users/students/reset-password-batch")
def reset_student_password_batch(
    data: BatchResetStudentPasswordRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """批量重置学生密码（重置为学号）"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    ids = list(dict.fromkeys([int(x) for x in (data.user_ids or []) if x is not None]))
    class_id = int(data.class_id) if data.class_id is not None else None
    if len(ids) == 0 and class_id is None:
        raise HTTPException(status_code=400, detail="学生ID或班级ID不能为空")

    query = db.query(SysUser).filter(SysUser.role == "STUDENT")

    if current_user.role == "TEACHER":
        teacher_class_ids = [c.id for c in db.query(EduClass).filter(EduClass.teacher_id == current_user.id).all()]
        if len(teacher_class_ids) == 0:
            raise HTTPException(status_code=403, detail="无可管理班级")
        allowed_student_ids = [
            s[0] for s in db.query(EduClassStudent.student_id)
            .filter(EduClassStudent.class_id.in_(teacher_class_ids))
            .distinct()
            .all()
        ]
        if len(allowed_student_ids) == 0:
            raise HTTPException(status_code=403, detail="无可管理学生")
        query = query.filter(SysUser.id.in_(allowed_student_ids))

    if class_id is not None:
        edu_class = db.query(EduClass).filter(EduClass.id == class_id).first()
        if not edu_class:
            raise HTTPException(status_code=404, detail="班级不存在")
        if current_user.role == "TEACHER" and edu_class.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权限管理班级")
        class_student_ids = [
            s[0] for s in db.query(EduClassStudent.student_id)
            .filter(EduClassStudent.class_id == class_id)
            .distinct()
            .all()
        ]
        if len(class_student_ids) == 0:
            return {
                "success": 0,
                "failed": 0,
                "reset_ids": [],
                "missing_ids": [],
                "message": "该班级暂无学生"
            }
        query = query.filter(SysUser.id.in_(class_student_ids))

    if len(ids) > 0:
        query = query.filter(SysUser.id.in_(ids))

    students = query.all()
    found_ids = {s.id for s in students}
    missing_ids = [x for x in ids if x not in found_ids]

    for s in students:
        new_pwd = s.student_id or s.username
        s.password_hash = get_password_hash(new_pwd)

    db.commit()

    return {
        "success": len(students),
        "failed": len(missing_ids),
        "reset_ids": [s.id for s in students],
        "missing_ids": missing_ids,
        "message": f"已重置 {len(students)} 个学生密码为学号"
    }


# ==================== 老师管理接口 ====================
@router.get("/users/teachers")
def get_teachers(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取老师列表"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    teachers = db.query(SysUser).filter(SysUser.role == "TEACHER").all()
    return {
        "items": [{"id": t.id, "username": t.username, "real_name": t.real_name, "college": t.college, "phone": t.phone, "email": t.email} for t in teachers]
    }


@router.post("/users/teachers")
def create_teacher(
    user_data: CreateUserRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """添加老师"""
    if current_user.role not in ["ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 工号+学院唯一绑定校验
    if user_data.teacher_id and user_data.college:
        ensure_teacher_binding_unique(
            db,
            user_data.teacher_id,
            user_data.real_name,
            user_data.college
        )

    existing = db.query(SysUser).filter(SysUser.username == user_data.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="工号已存在")

    # 默认密码：使用工号，必须提供工号
    if not user_data.teacher_id:
        raise HTTPException(status_code=400, detail="工号不能为空")
    pwd = user_data.password if user_data.password else user_data.teacher_id

    new_teacher = SysUser(
        username=user_data.username,
        real_name=user_data.real_name,
        password_hash=get_password_hash(pwd),
        role="TEACHER",
        phone=user_data.phone,
        email=user_data.email,
        college=user_data.college,
        teacher_id=user_data.teacher_id,
        class_id=user_data.class_id
    )
    is_sqlite = getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"
    if is_sqlite:
        last_id = db.query(SysUser.id).order_by(SysUser.id.desc()).first()
        new_teacher.id = int((last_id[0] if last_id else 0) + 1)
    db.add(new_teacher)
    db.commit()
    db.refresh(new_teacher)

    return {"id": new_teacher.id, "username": new_teacher.username, "real_name": new_teacher.real_name}


@router.put("/users/teachers/{user_id}")
def update_teacher(
    user_id: int,
    user_data: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """编辑老师信息"""
    if current_user.role not in ["ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    teacher = db.query(SysUser).filter(SysUser.id == user_id, SysUser.role == "TEACHER").first()
    if not teacher:
        raise HTTPException(status_code=404, detail="老师不存在")

    # 如果修改了绑定字段，需要校验唯一性
    new_teacher_id = user_data.teacher_id if user_data.teacher_id is not None else teacher.teacher_id
    new_real_name = user_data.real_name if user_data.real_name is not None else teacher.real_name
    new_college = user_data.college if user_data.college is not None else teacher.college

    if user_data.teacher_id is not None or user_data.real_name is not None or user_data.college is not None:
        ensure_teacher_binding_unique(
            db,
            new_teacher_id,
            new_real_name,
            new_college,
            exclude_user_id=user_id
        )

    if user_data.real_name is not None:
        teacher.real_name = user_data.real_name
    if user_data.phone is not None:
        teacher.phone = user_data.phone
    if user_data.email is not None:
        teacher.email = user_data.email
    if user_data.college is not None:
        teacher.college = user_data.college
    if user_data.teacher_id is not None:
        teacher.teacher_id = user_data.teacher_id

    db.commit()
    db.refresh(teacher)

    return {"id": teacher.id, "username": teacher.username, "real_name": teacher.real_name}


@router.delete("/users/teachers/{user_id}")
def delete_teacher(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """删除老师"""
    if current_user.role not in ["ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    teacher = db.query(SysUser).filter(SysUser.id == user_id, SysUser.role == "TEACHER").first()
    if not teacher:
        raise HTTPException(status_code=404, detail="老师不存在")

    # 清除班级授课关系
    db.query(EduClass).filter(EduClass.teacher_id == user_id).update({"teacher_id": None})

    db.delete(teacher)
    db.commit()

    return {"message": "删除成功"}


@router.post("/users/teachers/{user_id}/reset-password")
def reset_teacher_password(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """重置老师密码"""
    if current_user.role not in ["ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    teacher = db.query(SysUser).filter(SysUser.id == user_id, SysUser.role == "TEACHER").first()
    if not teacher:
        raise HTTPException(status_code=404, detail="老师不存在")

    new_pwd = teacher.teacher_id or teacher.username
    teacher.password_hash = get_password_hash(new_pwd)
    db.commit()

    return {"message": "密码已重置为工号"}


# ==================== 批量导入接口 ====================
class ImportStudentRequest(BaseModel):
    students: list  # [{"username": "学号", "real_name": "姓名", "class_id": 班级ID, "student_id": "学号", "password": "密码"}]

@router.post("/users/students/import")
def import_students(
    data: ImportStudentRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """批量导入学生"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    is_sqlite = getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"
    results = []
    errors = []

    for item in data.students:
        username = item.get("username")
        real_name = item.get("real_name")
        class_id = item.get("class_id")
        student_id = item.get("student_id", username)
        password = item.get("password")

        if not username or not real_name:
            errors.append(f"缺少必要信息: {item}")
            continue

        # 学号不能为空
        if not student_id:
            errors.append(f"学号不能为空: {username}")
            continue

        # 班级校验
        edu_class = db.query(EduClass).filter(EduClass.id == class_id).first()
        if not edu_class:
            errors.append(f"班级不存在: class_id={class_id}")
            continue
        if current_user.role == "TEACHER" and edu_class.teacher_id != current_user.id:
            errors.append(f"无权限管理班级: {class_id}")
            continue

        existing = db.query(SysUser).filter(SysUser.username == username).first()
        if existing and existing.role != "STUDENT":
            errors.append(f"账号已存在且不是学生: {username}")
            continue

        # 学号+班级唯一绑定校验
        if student_id and class_id:
            try:
                ensure_student_binding_unique(
                    db,
                    student_id,
                    real_name,
                    class_id,
                    None,
                    exclude_user_id=existing.id if existing else None
                )
            except HTTPException as e:
                errors.append(f"学号 {student_id}: {e.detail}")
                continue

        if existing:
            pwd = password if password else student_id
            existing.real_name = real_name
            if student_id:
                existing.student_id = student_id
            if class_id:
                existing.class_id = class_id
            existing.password_hash = get_password_hash(pwd)
            db.commit()
            student = existing
        else:
            # 创建新用户，默认密码使用学号
            pwd = password if password else student_id
            student = SysUser(
                username=username,
                real_name=real_name,
                password_hash=get_password_hash(pwd),
                role="STUDENT",
                student_id=student_id,
                class_id=class_id
            )
            if is_sqlite:
                last_id = db.query(SysUser.id).order_by(SysUser.id.desc()).first()
                student.id = int((last_id[0] if last_id else 0) + 1)
            db.add(student)
            db.commit()
            db.refresh(student)

        # 绑定班级关系
        if class_id:
            exists = db.query(EduClassStudent).filter(
                EduClassStudent.class_id == class_id,
                EduClassStudent.student_id == student.id
            ).first()
            if not exists:
                enrollment = EduClassStudent(class_id=class_id, student_id=student.id)
                if is_sqlite:
                    last_enroll_id = db.query(EduClassStudent.id).order_by(EduClassStudent.id.desc()).first()
                    enrollment.id = int((last_enroll_id[0] if last_enroll_id else 0) + 1)
                db.add(enrollment)
                db.commit()

        results.append({"id": student.id, "username": student.username, "real_name": student.real_name})

    return {
        "success": len(results),
        "failed": len(errors),
        "results": results,
        "errors": errors
    }


class ImportTeacherRequest(BaseModel):
    teachers: list  # [{"username": "工号", "real_name": "姓名", "college": "学院", "phone": "手机", "email": "邮箱", "teacher_id": "工号", "password": "密码"}]


@router.post("/users/teachers/import")
def import_teachers(
    data: ImportTeacherRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """批量导入老师"""
    if current_user.role not in ["ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    is_sqlite = getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"
    results = []
    errors = []

    for item in data.teachers:
        username = (item.get("username") or "").strip()
        real_name = (item.get("real_name") or "").strip()
        college = (item.get("college") or "").strip() or None
        phone = (item.get("phone") or "").strip() or None
        email = (item.get("email") or "").strip() or None
        teacher_id = (item.get("teacher_id") or "").strip() or username
        password = (item.get("password") or "").strip() or None

        if not username or not real_name:
            errors.append(f"缺少必要信息: {item}")
            continue

        if not teacher_id:
            errors.append(f"工号不能为空: {username}")
            continue

        existing = db.query(SysUser).filter(SysUser.username == username).first()
        if existing and existing.role != "TEACHER":
            errors.append(f"账号已存在且不是教师: {username}")
            continue

        try:
            ensure_teacher_binding_unique(
                db,
                teacher_id,
                real_name,
                college,
                exclude_user_id=existing.id if existing else None
            )
        except HTTPException as e:
            errors.append(f"工号 {teacher_id}: {e.detail}")
            continue

        if existing:
            existing.real_name = real_name
            existing.teacher_id = teacher_id
            existing.college = college
            existing.phone = phone
            existing.email = email
            if password:
                existing.password_hash = get_password_hash(password)
            db.commit()
            teacher = existing
        else:
            pwd = password if password else teacher_id
            teacher = SysUser(
                username=username,
                real_name=real_name,
                password_hash=get_password_hash(pwd),
                role="TEACHER",
                phone=phone,
                email=email,
                college=college,
                teacher_id=teacher_id
            )
            if is_sqlite:
                last_id = db.query(SysUser.id).order_by(SysUser.id.desc()).first()
                teacher.id = int((last_id[0] if last_id else 0) + 1)
            db.add(teacher)
            db.commit()
            db.refresh(teacher)

        results.append({"id": teacher.id, "username": teacher.username, "real_name": teacher.real_name})

    return {
        "success": len(results),
        "failed": len(errors),
        "results": results,
        "errors": errors
    }
