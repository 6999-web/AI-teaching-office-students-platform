# ==================== Python 基础镜像 ====================
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# ==================== 安装系统依赖 ====================
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# ==================== 复制依赖文件 ====================
COPY backend/requirements.txt /app/requirements.txt

# ==================== 安装Python依赖 ====================
RUN pip install --no-cache-dir -r /app/requirements.txt

# ==================== 复制应用代码 ====================
COPY backend /app/backend
COPY main.py /app/
COPY .env.example /app/.env.example

# ==================== 创建日志目录 ====================
RUN mkdir -p /app/logs /app/uploads

# ==================== 暴露端口 ====================
EXPOSE 8000

# ==================== 启动命令 ====================
# 开发环境
# CMD ["python", "main.py"]

# 生产环境 (使用gunicorn)
CMD ["python", "main.py"]
