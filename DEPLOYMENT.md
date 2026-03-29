# 教育平台部署与开发说明

## 📋 项目概述

人工智能教学平台是一个基于 Python FastAPI + Vue 3 的教育管理系统，支持课程资源管理、在线答辩、成绩管理、论坛讨论等功能。

---

## ✅ 已完成功能

### 核心功能
- [x] 用户认证系统（学生/教师/管理员）
- [x] 课程与班级管理
- [x] 资源与作品上传（支持多文件：PPT/DOC/视频/代码）
- [x] 作品审核机制
- [x] 在线答辩流程管理
- [x] 成绩规则配置与计算
- [x] 课程论坛（发帖/回复/审核）
- [x] 超星学习数据同步
- [x] QQ机器人集成
- [x] 技能系统与知识库
- [x] 归档管理

### 实时功能
- [x] WebSocket 实时通信
- [x] 论坛实时推送（新帖子/回复/审核通知）
- [x] 作品审核状态实时推送
- [x] 答辩状态实时更新

### 技术实现
- [x] 后端：FastAPI + SQLAlchemy
- [x] 前端：Vue 3 + Vite + Tailwind CSS + Pinia
- [x] 数据库：SQLite（开发）/ MySQL（生产）
- [x] 文件存储：本地存储 + 腾讯云COS

---

## 🔄 开发中功能

### 进行中的功能
- [开发中] AI 资讯功能 - 正在接入AI新闻资讯API
- [开发中] 飞书集成 - 飞书消息推送对接中

### 待优化项
- [待优化] 数据库从 SQLite 迁移到 MySQL
- [待优化] 前端性能优化（大量数据时的虚拟滚动）
- [待优化] 单元测试覆盖

---

## ⏳ 待完善功能

### 重要功能缺失
- [ ] 成绩发布通知（学生端查看成绩）- 前端页面待完善
- [ ] 个人中心 - 作品集展示页
- [ ] 站内消息系统 - 目前仅支持 WebSocket 推送，无独立消息中心

### 第三方集成
- [ ] 邮件通知服务
- [ ] 短信通知服务

### 高级功能
- [ ] 数据统计与报表导出
- [ ] 操作日志审计
- [ ] 系统监控与告警

---

## 🚀 部署步骤

### 1. 环境准备

```bash
# Python 3.9+
# Node.js 18+
# MySQL 8.0+ (可选，生产环境使用)
```

### 2. 后端部署

```bash
# 进入后端目录
cd backend

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 初始化数据库（SQLite）
# 首次运行自动创建数据库和表
python main.py
```

### 3. 前端部署

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 开发模式
npm run dev

# 生产构建
npm run build

# 构建产物在 dist/ 目录
```

### 4. 使用 SQLite 数据库（已导出）

```bash
# 项目已包含导出的 SQL 文件
# edu_platform_dev.sql

# 如需重新导入
sqlite3 edu_platform_dev.db < edu_platform_dev.sql
```

### 5. 配置说明

数据库配置在 `backend/app/config.py`：

```python
# 开发环境（SQLite）
DATABASE_URL = "sqlite:///backend/edu_platform_dev.db"

# 生产环境（MySQL）
# DATABASE_URL = "mysql+pymysql://user:password@localhost:3306/edu_platform"
```

---

## 📁 项目结构

```
教育平台/
├── main.py                      # 后端入口
├── requirements.txt             # Python依赖
├── edu_platform_dev.sql         # 数据库SQL文件 ⭐
├── README.md                    # 项目说明
├── 更新说明.md                  # 更新日志
│
├── backend/                     # 后端
│   ├── app/
│   │   ├── config.py           # 配置文件
│   │   ├── socket_service.py  # WebSocket服务
│   │   ├── models/            # 数据模型
│   │   │   └── models.py
│   │   └── routers/           # API路由
│   │       ├── auth.py        # 认证
│   │       ├── forum.py       # 论坛
│   │       ├── resources.py    # 资源
│   │       ├── defense.py     # 答辩
│   │       ├── scores.py      # 成绩
│   │       ├── dashboard.py   # 首页统计
│   │       ├── archives.py    # 归档
│   │       ├── teams.py      # 团队管理
│   │       ├── chaoxing.py   # 超星数据
│   │       └── qq_robot.py   # QQ机器人
│   │
│   └── edu_platform_dev.db    # SQLite数据库文件
│
├── frontend/                   # 前端
│   ├── src/
│   │   ├── views/            # 页面组件
│   │   ├── components/       # 公共组件
│   │   ├── utils/            # 工具函数
│   │   │   └── socket.js    # WebSocket封装
│   │   ├── api/              # API封装
│   │   ├── stores/           # Pinia状态
│   │   └── router/           # 路由配置
│   └── package.json
│
└── 原型图/                     # 设计原型
```

---

## 👤 初始账号

| 角色 | 用户名 | 密码 | 说明 |
|------|--------|------|------|
| 学生 | 2023123456 | 2023123456 | 学号 |
| 教师 | T2024001 | T2024001 | 工号 |
| 管理员 | ADMIN001 | ADMIN001 | 系统管理 |

---

## 🔧 常用命令

```bash
# 后端热重载
python main.py

# 前端热重载
cd frontend && npm run dev

# 前端构建
cd frontend && npm run build

# 重新初始化数据库
cd backend
python -c "from app.models.models import init_db; init_db()"
```

---

## 📞 技术支持

- 后端技术：FastAPI, SQLAlchemy, python-socketio
- 前端技术：Vue 3, Vite, Tailwind CSS, Pinia, ECharts
- 数据库：SQLite (开发) / MySQL (生产)
- 实时通信：Socket.IO

---

## ⚠️ 注意事项

1. **数据库**：开发环境使用 SQLite，生产环境建议迁移到 MySQL
2. **端口**：后端默认 8000，前端默认 5173
3. **CORS**：当前配置允许所有来源，生产环境需限制
4. **安全**：生产部署时请修改 `SECRET_KEY` 和数据库密码
5. **文件存储**：大文件推荐配置腾讯云 COS

---

*最后更新：2026年3月15日*
