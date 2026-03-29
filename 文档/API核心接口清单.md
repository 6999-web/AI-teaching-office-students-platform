# RESTful API 核心接口清单

基于本项目“前后端分离”的技术架构与前端交互设计，梳理出供 Vue 前端调用的核心后端 (Python FastAPI) RESTful 接口清单。全局接口前缀假定为 `/api/v1`。

## 1. 认证与用户模块 (Auth & User)
处理登录与当前个人信息获取。

| 接口路径 | HTTP 方法 | 用途说明 | 核心入参/出参 |
|---|---|---|---|
| `/auth/login` | `POST` | 用户登录 | 入：学号/工号、密码<br>出：Token(JWT) |
| `/auth/logout` | `POST` | 用户登出 | 入：Header Token |
| `/users/me` | `GET` | 获取当前用户信息 | 出：User (含当前角色权限) |

---

## 2. 教学组织架构模块 (Education Basic)
支撑页面顶部的学期切换、班级选择以及下拉框数据源。

| 接口路径 | HTTP 方法 | 用途说明 | 核心入参/出参 |
|---|---|---|---|
| `/semesters` | `GET` | 获取学期列表及当前学期 | 出：List<Semester>, current_id |
| `/courses` | `GET` | 获取当前教师/学生名下的课程 | 入：`semester_id`<br>出：List<Course> |
| `/classes/{class_id}/students`| `GET` | 查询指定班级下的学生名单 | 出：List<Student> (支持分页/搜姓名) |

---

## 3. 超星数据集成模块 (ChaoXing Sync)
用于后台触发同步动作，以及前台图表展示学生的客观学习行为数据。

| 接口路径 | HTTP 方法 | 用途说明 | 核心入参/出参 |
|---|---|---|---|
| `/chaoxing/sync/trigger` | `POST` | 教师手动触发立刻拉取超星最新数据 | 入：`class_id`<br>出：同步状态(成功条数) |
| `/chaoxing/records/{class_id}`| `GET` | 获取班级同学的日常学习进度与签到情况 | 出：List<ChaoXingRecord> (含视频时长等) |
| `/chaoxing/materials/{course_id}`| `GET` | 拉取超星的课件大纲链接 | 出：超星侧的章节名称及外跳 URL 链接 |

---

## 4. 资源与学生作品大厅模块 (Resources & Projects)
处理展示大厅卡片数据与教师端资料审核。

| 接口路径 | HTTP 方法 | 用途说明 | 核心入参/出参 |
|---|---|---|---|
| `/resources/upload` | `POST` | 学生上传项目作品与资料 | 入：Multipart-Form (附件/项目名等) |
| `/resources` | `GET` | 拉取大厅资料列表 (卡片瀑布流数据) | 入：筛选项(`category`, 搜索词)<br>出：分页结果 |
| `/resources/{id}/audit` | `PUT` | 教师审核资源资料 (过审/驳回) | 入：`audit_status`, 驳回理由 |
| `/resources/{id}/download` | `GET` | 下载/获取文件真实访问流 | (受限作品如导论A抛错提醒无权下载) |
| `/resources/{id}/preview` | `GET` | 拉取资源预览地址（供受限作品在线看）| 出：预览流或沙箱预览链接 |

---

## 5. 课程交流论坛模块 (Forum)
支持帖子浏览与“先发后审”流程。

| 接口路径 | HTTP 方法 | 用途说明 | 核心入参/出参 |
|---|---|---|---|
| `/forum/posts` | `POST` | 发布新贴 | 入：`class_id`, `title`, `content` |
| `/forum/posts` | `GET` | 获取贴吧列表 | 入：筛选(`audit_status`判断是否显示未审核) |
| `/forum/posts/{id}` | `GET` | 帖子详情与回帖一览 | 出：PostDetail, replies |
| `/forum/posts/{id}/replies` | `POST` | 新增跟帖/评论 | 入：`content` |
| `/forum/posts/{id}/audit` | `PUT` | 教师审批涉嫌违规或未审核的帖子 | 入：`status`(Approved/Rejected) |

---

## 6. 在线答辩整合核心模块 (Defense Flow)
**重构前端 UI 后，由系统在后台代发请求给旧版自研答辩系统。**

| 接口路径 | HTTP 方法 | 用途说明 | 核心入参/出参 |
|---|---|---|---|
| `/defense/projects/sync` | `POST` | 同步学生答辩记录与状态基线库 | 查老系统该班级还有谁没建档 |
| `/defense/{id}/status` | `GET` | 获取某个答辩项目的当前进度流转节点 | 出：`stage`(草稿/待评审等) |
| `/defense/materials/submit` | `POST` | 在新 UI 提交答辩文档，转推给老系统 | 入：`project_id`, `files_info` |
| `/defense/{id}/score` | `POST` | 教师在新右侧面板打分，透传给老系统存储 | 入：分数项指标, `comment`(评语文本) |

---

## 7. 成绩考核核心计分模块 (Scoring System)
完成三大模块成绩的汇总拉取、教师修改权重基数与最终成绩出表。

| 接口路径 | HTTP 方法 | 用途说明 | 核心入参/出参 |
|---|---|---|---|
| `/scores/rules/{class_id}` | `PUT` | 教师修改当前班级的算分比例规则 | 入：签到/超星/答辩占比 (加总=1) |
| `/scores/records/{class_id}`| `GET` | 拉取全班成绩大表用于前端横向渲染 | 出：每个学生的各项明细分及动态计算的总分 |
| `/scores/records/{id}/base` | `PUT` | 教师微调某位同学的某一单项得分(防篡改)| 入：需改项(`base_checkin_score`等)、修正值 |
