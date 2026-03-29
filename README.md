# 人工智能教学平台

教育平台后端和前端项目，基于 Python FastAPI + Vue 3，包含完整的课程管理、资源上传、在线答辩、成绩管理、论坛讨论等功能。

## 项目地址

- Git：https://gitee.com/gxpc/one-hundred-and-twenty-three.git

## 项目结构

```
教育平台/
├── main.py                      # 后端主入口
├── requirements.txt             # Python依赖
├── edu_platform_dev.sql         # 数据库SQL文件
├── DEPLOYMENT.md                # 部署说明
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
│   │       ├── resources.py   # 资源
│   │       ├── defense.py     # 答辩
│   │       ├── scores.py      # 成绩
│   │       ├── dashboard.py   # 首页统计
│   │       ├── archives.py    # 归档
│   │       ├── teams.py       # 团队管理
│   │       ├── chaoxing.py    # 超星数据
│   │       └── qq_robot.py    # QQ机器人
│   │
│   └── edu_platform_dev.db    # SQLite数据库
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

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python FastAPI + SQLAlchemy + python-socketio |
| 前端 | Vue 3 + Vite + Tailwind CSS + Pinia + ECharts |
| 数据库 | SQLite (开发) / MySQL (生产) |
| 实时通信 | WebSocket (Socket.IO) |
| 文件存储 | 本地存储 + 腾讯云COS |

## 功能模块

### ✅ 已完成
- **用户认证**: 学生/教师/管理员三种角色，登录注册
- **课程管理**: 学期、课程、班级管理
- **资源与作品**: 学生上传作品(PPT/DOC/视频/代码)、教师审核
- **在线答辩**: 答辩流程管理、教师打分、状态实时推送
- **成绩管理**: 成绩规则配置、成绩计算与展示
- **课程论坛**: 发帖、回复、审核、实时推送
- **团队管理**: 团队创建、成员管理
- **归档管理**: 作品归档、批量操作
- **超星数据**: 学习数据同步
- **QQ机器人**: 消息推送、技能系统、知识库
- **实时推送**: WebSocket 实时通知

### 🔄 开发中
- AI 资讯功能
- 飞书集成

### ⏳ 待完善
- 成绩发布通知
- 站内消息系统
- 邮件/短信通知

## 快速启动

### 1. 后端启动

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

后端服务：http://localhost:8000

### 2. 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端服务：http://localhost:5173

### 3. 数据库初始化

项目已包含 `edu_platform_dev.sql`，如需重新导入：

```bash
sqlite3 edu_platform_dev.db < edu_platform_dev.sql
```

## 初始账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 学生 | 2023123456 | 2023123456 |
| 教师 | T2024001 | T2024001 |
| 管理员 | ADMIN001 | ADMIN001 |

## API 文档

启动后端后访问：http://localhost:8000/docs

## 部署说明

详见 [DEPLOYMENT.md](./DEPLOYMENT.md)

## 更新日志

详见 [更新说明.md](./更新说明.md)

---

*最后更新：2026年3月15日*
