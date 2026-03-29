import sys
from pathlib import Path
import logging

# 配置基础日志 - 必须在其他 logger 获取之前配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("api")

# 添加项目根目录到 Python 路径
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import starlette.exceptions as exc
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import socketio
import time

from backend.app.routers import auth, chaoxing, forum, resources, defense, defense_application, scores, dashboard, qq_robot, feishu, teams, archives, ai_news, notifications
from backend.app.models.models import (
    init_db,
    get_db,
    SysUser,
    EduSemester,
    EduCourse,
    EduClass,
    EduClassStudent,
    CxLearningRecord,
    ResProjectWork,
    ForumPost,
    ForumReply
)
from backend.app import socket_service

app = FastAPI(title="人工智能教学平台", version="1.0.0", description="教育平台后端API")

# ==================== 日志中间件 ====================
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    # 使用 logger 记录，并强制刷新
    log_msg = f"{request.method} {request.url.path} - {response.status_code} ({process_time:.2f}ms)"
    logger.info(log_msg)
    # 同时使用 print 作为双重保险，因为 print 在某些环境下更直接
    print(f"DEBUG_LOG: {log_msg}", flush=True)
    return response

# 配置请求最大大小（2GB）
app.state.max_upload_size = 2 * 1024 * 1024 * 1024  # 2GB

# 自定义异常处理器处理大文件
@app.exception_handler(exc.HTTPException)
async def http_exception_handler(request, exc):
    if exc.status_code == 413:
        return JSONResponse(
            status_code=413,
            content={"detail": "文件太大，请压缩后上传或分批上传"}
        )
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

from backend.app.config import (
    CORS_ORIGINS,
    DEBUG,
    HOST,
    PORT
)

init_db()
logger.info("数据库初始化完成")

# 创建 SocketIO 应用
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins="*",
    ping_timeout=60,
    ping_interval=25
)

# 设置 SocketIO 服务器实例到 socket_service
socket_service.set_sio_server(sio)

# 创建 ASGI 应用包装
socket_app = socketio.ASGIApp(sio, socketio_path='/socket.io')


# ==================== SocketIO 事件处理 ====================
@sio.event
async def connect(sid, environ, auth=None):
    """客户端连接"""
    user_id = auth.get('user_id') if auth else None
    class_id = auth.get('class_id') if auth else None
    role = auth.get('role') if auth else None
    await socket_service.socket_manager.connect(sid, user_id, class_id, role)
    print(f"Client connected: {sid}, user: {user_id}, class: {class_id}, role: {role}")


@sio.event
async def disconnect(sid):
    """客户端断开"""
    socket_service.socket_manager.disconnect(sid)
    print(f"Client disconnected: {sid}")


@sio.event
async def join_class(sid, data):
    """用户加入班级房间"""
    class_id = data.get('class_id')
    if class_id:
        await sio.enter_room(sid, f"class_{class_id}")
        print(f"Client {sid} joined class_{class_id}")


@sio.event
async def leave_class(sid, data):
    """用户离开班级房间"""
    class_id = data.get('class_id')
    if class_id:
        await sio.leave_room(sid, f"class_{class_id}")
        print(f"Client {sid} left class_{class_id}")


# ==================== 辅助推送函数 ====================
async def broadcast_to_class(class_id: int, event: str, data: dict):
    """向班级内所有在线用户广播"""
    await sio.emit(event, data, room=f"class_{class_id}")


async def notify_user(user_id: int, event: str, data: dict):
    """通知特定用户"""
    sids = socket_service.socket_manager.get_user_sids(user_id)
    for sid in sids:
        await sio.emit(event, data, room=sid)


# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载上传文件目录
UPLOADS_DIR = BASE_DIR / "backend" / "uploads"
if UPLOADS_DIR.exists():
    app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# 挂载 SocketIO 应用
app.mount("/socket.io", socket_app)

# 注册路由
app.include_router(auth.router)
app.include_router(chaoxing.router)
app.include_router(forum.router)
app.include_router(resources.router)
app.include_router(defense.router)
app.include_router(defense_application.router)
app.include_router(scores.router)
app.include_router(dashboard.router)
app.include_router(qq_robot.router, prefix="/api/v1/qq-robot")
app.include_router(feishu.router, prefix="/api/v1")
app.include_router(teams.router)
app.include_router(archives.router)
app.include_router(ai_news.router, prefix="/api/v1")
app.include_router(notifications.router)


# ==================== 页面路由（静态HTML） ====================
PROTOTYPE_DIR = BASE_DIR / "原型图"


@app.get("/")
def home():
    """首页 - 重定向到静态页面"""
    from starlette.responses import FileResponse
    return FileResponse(PROTOTYPE_DIR / "新.html")


@app.get("/@vite/client")
def vite_client_stub():
    from starlette.responses import Response
    return Response("export {};\n", media_type="application/javascript")


@app.get("/@vite/env")
def vite_env_stub():
    from starlette.responses import Response
    return Response("export {};\n", media_type="application/javascript")


# ==================== 模拟数据接口（兼容旧版） ====================

@app.get("/api/health")
def health():
    from datetime import datetime, timezone
    return {
        "status": "ok",
        "time": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0"
    }


@app.get("/api/health/ready")
def health_ready():
    """健康检查就绪端点"""
    from datetime import datetime, timezone
    return {
        "status": "ready",
        "time": datetime.now(timezone.utc).isoformat()
    }


@app.get("/api/course/current")
def get_current_course(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(auth.get_current_user_optional)
):
    current_semester = db.query(EduSemester).filter(EduSemester.is_current == True).first()
    semester_name = current_semester.name if current_semester else ""

    class_query = db.query(EduClass)
    if current_user:
        if current_user.role == "TEACHER":
            class_query = class_query.filter(EduClass.teacher_id == current_user.id)
        elif current_user.role == "STUDENT":
            class_ids = db.query(EduClassStudent.class_id).filter(
                EduClassStudent.student_id == current_user.id
            ).all()
            class_ids = [c[0] for c in class_ids]
            class_query = class_query.filter(EduClass.id.in_(class_ids)) if class_ids else class_query.filter(EduClass.id == -1)
    if current_semester:
        class_query = class_query.filter(EduClass.semester_id == current_semester.id)

    current_class = class_query.first()
    course_name = ""
    if current_class:
        course = db.query(EduCourse).filter(EduCourse.id == current_class.course_id).first()
        course_name = course.name if course else ""

    return {
        "semester": semester_name,
        "course_name": course_name
    }


@app.get("/api/user/me")
def get_me(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(auth.get_current_user_optional)
):
    user = current_user or db.query(SysUser).order_by(SysUser.id.asc()).first()
    return {
        "name": user.real_name if user else "",
        "student_id": user.username if user else "",
        "role": user.role.lower() if user else ""
    }


@app.get("/api/dashboard/progress")
def get_progress(
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(auth.get_current_user_optional)
):
    record_query = db.query(CxLearningRecord).order_by(CxLearningRecord.sync_time.desc())
    if current_user and current_user.role == "STUDENT":
        record_query = record_query.filter(CxLearningRecord.student_id == current_user.id)
    record = record_query.first()

    attendance_rate = 0
    tasks_completed = 0
    tasks_total = 0
    sync_note = ""

    if record:
        tasks_total = 10
        task_rate = float(record.task_completion_rate or 0) / 100
        tasks_completed = int(round(tasks_total * task_rate))
        attendance_rate = min(1.0, max(0.0, float(record.checkin_count or 0) / 10))
        sync_note = f"最近同步：{record.sync_time.strftime('%Y-%m-%d %H:%M')}"

    return {
        "attendance_rate": attendance_rate,
        "tasks_completed": tasks_completed,
        "tasks_total": tasks_total,
        "sync_note": sync_note
    }


@app.get("/api/projects/featured")
def get_featured_projects(
    db: Session = Depends(get_db)
):
    total = db.query(ResProjectWork).count()
    projects = db.query(ResProjectWork).order_by(ResProjectWork.created_at.desc()).limit(6).all()

    tag_map = {
        "PRACTICE": ("实践创新", "emerald", "lightbulb"),
        "INTRO_A": ("导论A优秀作品", "blue", "award"),
        "NORMAL": ("一般资源", "gray", "folder-open")
    }

    items = []
    for project in projects:
        tag, tag_color, icon = tag_map.get(project.category, ("作品展示", "blue", "folder-open"))
        class_name = ""
        if project.class_id:
            edu_class = db.query(EduClass).filter(EduClass.id == project.class_id).first()
            class_name = edu_class.name if edu_class else ""
        meta = " · ".join([part for part in [class_name, project.team_members] if part])
        items.append({
            "tag": tag,
            "tag_color": tag_color,
            "title": project.title,
            "meta": meta,
            "views": 0,
            "icon": icon
        })

    return {
        "total": total,
        "items": items
    }


@app.get("/api/forum/hot-topics")
def get_hot_topics(
    db: Session = Depends(get_db)
):
    def format_time_ago(ts: Optional[datetime]) -> str:
        if not ts:
            return "未知"
        delta = datetime.now() - ts
        minutes = int(delta.total_seconds() / 60)
        if minutes < 60:
            return f"{minutes} 分钟前"
        hours = int(minutes / 60)
        if hours < 24:
            return f"{hours} 小时前"
        days = int(hours / 24)
        return f"{days} 天前"

    posts = db.query(ForumPost).filter(ForumPost.audit_status == "APPROVED").all()
    ranked = []
    for post in posts:
        reply_count = db.query(ForumReply).filter(ForumReply.post_id == post.id).count()
        ranked.append((post, reply_count))

    ranked.sort(key=lambda x: (x[1], x[0].created_at), reverse=True)
    items = [
        {
            "title": post.title,
            "replies": reply_count,
            "time_ago": format_time_ago(post.created_at)
        }
        for post, reply_count in ranked[:6]
    ]

    return {"items": items}


if __name__ == "__main__":
    import os
    import socket
    import uvicorn
    from backend.app.config import HOST, PORT, DEBUG

    def find_available_port(host: str, start_port: int, max_tries: int = 50) -> int:
        for port in range(start_port, start_port + max_tries):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind((host, port))
                    return port
                except OSError:
                    continue
        raise RuntimeError(f"无法找到可用端口（从 {start_port} 起尝试 {max_tries} 个）")

    # 优先从 config.py 或环境变量中获取端口，如果没有则探测 8000
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind((HOST, PORT))
        port = PORT
        print(f"✅ 使用配置端口 {PORT}")
    except OSError:
        port = find_available_port(HOST, 8000)
        print(f"⚠️ 端口 {PORT} 已被占用，使用备选端口 {port}")

    print(f"\n🚀 启动服务: http://localhost:{port}")
    print(f"📚 API 文档: http://localhost:{port}/docs")
    print(f"按 Ctrl+C 停止服务\n")

    # 直接运行 app 实例，避免通过字符串加载导致日志配置不生效
    uvicorn.run(
        app, 
        host=HOST, 
        port=port, 
        access_log=True, 
        log_level="info",
        proxy_headers=True,
        forwarded_allow_ips="*"
    )
