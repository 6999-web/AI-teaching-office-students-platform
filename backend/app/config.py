import os
from typing import Optional
from pathlib import Path
import secrets
import logging

# ==================== 环境变量配置 ====================
# 开发环境默认配置，生产环境通过环境变量覆盖

def _load_env_file(env_path: Path) -> None:
    try:
        if not env_path.exists() or not env_path.is_file():
            return
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            key = k.strip()
            val = v.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except Exception:
        return


ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
for _p in (ROOT_DIR / ".env", BACKEND_DIR / ".env"):
    _load_env_file(_p)

# 数据库配置
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    db_file = (BACKEND_DIR / "edu_platform.db").resolve()
    DATABASE_URL = f"sqlite:///{db_file.as_posix()}"

# JWT配置
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    ENV = os.getenv("ENV", "development").lower()
    if ENV == "production":
        raise ValueError("SECRET_KEY 环境变量未设置，请在 .env 文件中配置")
    SECRET_KEY = secrets.token_urlsafe(48)
    os.environ["SECRET_KEY"] = SECRET_KEY
    logging.getLogger("uvicorn.error").warning("SECRET_KEY 环境变量未设置，已为开发环境生成临时密钥")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))  # 24小时

# 服务器配置
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# CORS配置 - 生产环境应指定具体域名
CORS_ORIGINS = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://localhost:3000"
).split(",")

# 超星API配置（占位）
CHAOXING_API_KEY = os.getenv("CHAOXING_API_KEY", "")
CHAOXING_API_URL = os.getenv("CHAOXING_API_URL", "https://chaoxing.com/api")

# 文件上传配置
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", str(100 * 1024 * 1024)))  # 默认100MB

# 腾讯云COS配置（用于大文件存储）
COS_ENABLED = os.getenv("COS_ENABLED", "false").lower() == "true"
COS_SECRET_ID = os.getenv("COS_SECRET_ID", "")
COS_SECRET_KEY = os.getenv("COS_SECRET_KEY", "")
COS_REGION = os.getenv("COS_REGION", "ap-guangzhou")
COS_BUCKET = os.getenv("COS_BUCKET", "edu-platform-123456")
COS_PREFIX = os.getenv("COS_PREFIX", "edu_platform/")

# 日志配置
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "logs/app.log")
