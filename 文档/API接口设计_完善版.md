# 人工智能教学平台 - API接口设计清单 (V2完善版)

基于前期需求整理、前端 Demo 分析与底层数据库结构，对全站供前端交互使用的 RESTful API 进行补充和详细设计。
全局基础路径 (Base URL)：`/api/v1`

---

## 1. 认证与用户鉴权模块 (Auth & User)
负责用户登录、状态保持及用于前端视图动态挂载的角色路由控制。

| 接口标识 | HTTP 方法 | URI路径 | 用途与说明 | 核心入参 | 核心出参 |
|---|---|---|---|---|---|
| AUTH_01 | `POST` | `/auth/login` | 账户密码登录换取 Token | `{ username, password }` | `{ access_token, token_type }` |
| AUTH_02 | `POST` | `/auth/logout` | 退出登录状态 | Headers: Bearer Token | `{ message: "success" }` |
| USER_01 | `GET` | `/users/me` | **[重要]** 获取当前登录用户信息及权限，供前端渲染对应视图 | 无 | `{ id, username, real_name, role(STUDENT/TEACHER/ADMIN) }` |

---

## 2. 工作台与大盘统计模块 (Dashboard & Stats) - **新增**
专为前端首页（Dashboard）顶部的核心统计指标与图表提供合并数据源，避免前端进行多次独立请求。

| 接口标识 | HTTP 方法 | URI路径 | 用途与说明 | 核心入参 | 核心出参 |
|---|---|---|---|---|---|
| DASH_01 | `GET` | `/dashboard/stats` | 获取角色特定聚合统计数据 | `?semester_id=&class_id=` | **教师**: `{ student_count, pending_audits, pending_defenses, weekly_posts }` <br> **学生**: `{ joined_courses, pending_tasks, estimated_score }` |

---

## 3. 教学组织架构查询 (Education Basic)
提供学期、课程和班级人员架构信息的拉取。

| 接口标识 | HTTP 方法 | URI路径 | 用途与说明 | 核心入参 | 核心出参 |
|---|---|---|---|---|---|
| EDU_01 | `GET` | `/semesters` | 列表查询学期及标识当前活跃学期 | 无 | `[{ id, name, is_current }]` |
| EDU_02 | `GET` | `/courses` | 获取当前用户所属的课程列表 | `?semester_id=` | `[{ id, name, cover_url, description }]` |
| EDU_03 | `GET` | `/classes/{class_id}/students`| 班级花名册查询 | `?keyword=姓名` | `[{ student_id, real_name, username }]` |

---

## 4. 超星数据集成 (ChaoXing Sync)
用于从第三方抓取课程材料或学习过程追踪记录（给图表赋能）。

| 接口标识 | HTTP 方法 | URI路径 | 用途与说明 | 核心入参 | 核心出参 |
|---|---|---|---|---|---|
| CX_01 | `POST` | `/chaoxing/sync/trigger` | 根据班级立刻发起超星拉取任务 | `{ class_id }` | `{ status, fetched_count }` |
| CX_02 | `GET` | `/chaoxing/records/{class_id}`| 拉取班级/个人的随时间“学习活跃走势”图表数据源 | `?student_id=`(可选) | `[{ date, video_duration_min, checkin_count, task_rate }]` |
| CX_03 | `GET` | `/chaoxing/materials/{course_id}`| 获取某课程在超星上的课件章节目录及外跳链接 | 无 | `[{ chapter_name, external_link }]` |

---

## 5. 资源与学生作品大厅 (Resources)
支持普通资源分享、实践专区、以及控制导论A的特殊浏览下载权限。

| 接口标识 | HTTP 方法 | URI路径 | 用途与说明 | 核心入参 | 核心出参 |
|---|---|---|---|---|---|
| RES_01 | `POST` | `/resources/upload` | 上传作品材料（Multipart 文件流）| `file`, `title`, `category`, `team_members`, `class_id`, `practice_tag` | `{ id, file_url, status }` |
| RES_02 | `GET` | `/resources` | 资源大厅列表查询（综合过滤）| `?category=&keyword=&page=&size=` | `{ total, items: [{id, title, category, audit_status, is_downloadable...}] }` |
| RES_03 | `PUT` | `/resources/{id}/audit` | 教师审核资源（含驳回）| `{ audit_status(APPROVED/REJECTED), reject_reason }` | `{ status: "success" }` |
| RES_04 | `GET` | `/resources/{id}/download` | 发起附件下载，严格控制作品鉴权 | Headers: Token | `[Binary File Stream]` 或鉴权失败 403 |
| RES_05 | `GET` | `/resources/{id}/preview` | 请求文件在线预览流的资源地址 | Headers: Token | `{ preview_url }` |

---

## 6. 课程交流论坛 (Forum)
支持帖子动态刷新以及“先发后审”屏蔽标记规则。

| 接口标识 | HTTP 方法 | URI路径 | 用途与说明 | 核心入参 | 核心出参 |
|---|---|---|---|---|---|
| FORUM_01| `POST` | `/forum/posts` | 发布新帖子 | `{ class_id, title, content }` | `{ id, audit_status: "PENDING" }` |
| FORUM_02| `GET` | `/forum/posts` | 帖子瀑布流获取 | `?class_id=&status=` | `[{ id, title, author, created_at, audit_status, replies_count }]` |
| FORUM_03| `GET` | `/forum/posts/{id}` | 查看发帖详情和下属留言楼层 | 无 | `{ post_detail, replies: [{id, content, author, created_at}] }` |
| FORUM_04| `POST` | `/forum/posts/{id}/replies`| 针对帖子发表评论 | `{ content }` | `{ id, created_at }` |
| FORUM_05| `PUT` | `/forum/posts/{id}/audit` | 教师针对违规或被举报论坛帖的审批 | `{ status(APPROVED/REJECTED) }` | `{ status: "success" }` |

---

## 7. 答辩系统整合联动 (Defense Flow)
前端 UI 提交由新后端中转调用老自研系统的隐式 API。

| 接口标识 | HTTP 方法 | URI路径 | 用途与说明 | 核心入参 | 核心出参 |
|---|---|---|---|---|---|
| DEF_01 | `POST` | `/defense/projects/sync` | 初始化/同步全班级未建档学生的答辩基线任务记录 | `{ class_id }` | `{ synced_count }` |
| DEF_02 | `GET` | `/defense/{id}/status` | 查询进度步骤条所需的流转状态 | 无 | `{ stage (草稿/待评审/完成) }` |
| DEF_03 | `POST` | `/defense/materials/submit`| 点击“提交答辩材料”时触发的重构接口 | `{ project_id, files_list, group_info }` | `{ message: "submitted" }` |
| DEF_04 | `POST` | `/defense/{id}/score` | 教师打分提交（由中转代发）| `{ final_score, teacher_comment }` | `{ status: "success" }` |

---

## 8. 成绩考核与计算中心 (Scoring System)
成绩分配规则及可视化总大表调取。

| 接口标识 | HTTP 方法 | URI路径 | 用途与说明 | 核心入参 | 核心出参 |
|---|---|---|---|---|---|
| SCORE_01| `GET` | `/scores/rules/{class_id}` | 获取目前班级的各项成绩权重比例 | 无 | `{ weight_checkin, weight_cx_task, weight_defense }` |
| SCORE_02| `PUT` | `/scores/rules/{class_id}` | 教师修改大盘计算规则占比 | `{ weight_checkin, weight_cx_task, weight_defense }` | `{ status: "success" }` |
| SCORE_03| `GET` | `/scores/records/{class_id}`| 拉取全班所有成绩构成与折算结果用于渲染大宽表与分布图 | `?sort_by=` | `[{ student_id, real_name, base_checkin_score, base_cx_task_score, base_defense_score, computed_total }]` |
| SCORE_04| `PUT` | `/scores/records/{id}/base` | 对某学生的某项直接覆盖基础分 (如请假改签到缺勤) | `{ update_field, new_value }` | `{ new_computed_total }` |
