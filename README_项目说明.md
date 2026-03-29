# 人工智能教学平台

教育平台后端和前端项目，基于 Python FastAPI + Vue 3。

## 项目结构

```
教育平台/
├── main.py                 # 后端主入口
├── requirements.txt        # 后端依赖
├── backend/
│   └── app/
│       ├── config.py       # 配置文件
│       ├── models/         # 数据库模型
│       │   └── models.py
│       └── routers/        # API路由
│           ├── auth.py     # 认证模块
│           ├── chaoxing.py # 超星数据
│           ├── forum.py    # 论坛模块
│           ├── resources.py # 资源模块
│           ├── defense.py  # 答辩模块
│           └── scores.py   # 成绩模块
├── frontend/              # Vue前端
│   ├── src/
│   │   ├── views/        # 页面组件
│   │   ├── router/       # 路由配置
│   │   ├── stores/      # 状态管理
│   │   ├── api/         # API封装
│   │   └── assets/      # 样式文件
│   └── package.json
└── 原型图/                # 设计原型
    └── 新.html
```

## 快速启动

### 后端启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

后端服务运行在 http://localhost:8000

### 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端服务运行在 http://localhost:5173

## 功能模块

- **课程首页**: 核心指标统计、快捷访问、待处理事项
- **资源与作品**: 学生上传、教师审核、资源大厅
- **在线答辩**: 答辩流程管理、教师打分
- **课程论坛**: 发帖讨论、回复评论、审核机制
- **成绩管理**: 成绩规则配置、学生成绩表
- **系统设置**: 学期管理、课程管理

## 技术栈

- 后端: Python FastAPI + SQLAlchemy + MySQL
- 前端: Vue 3 + Vite + Tailwind CSS + Pinia
