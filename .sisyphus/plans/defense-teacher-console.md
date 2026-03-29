# Defense Live Teacher Console — Core Controls

TL;DR: Build a compact, robust teacher console with 5 core capabilities:
- 查看队伍 (Team viewer)
- 倒计时控制台 (Presenting timer + Scoring timer)
- 下一个环节 (Next stage)
- 下一组 (Next group)
- 当前阶段 (Current stage display)

Default timer settings
- 开始答辩倒计时（呈现阶段）: 10 分钟 = 600 秒
- 教师评分倒计时（评分阶段）: 1 分钟 = 60 秒

## 目标与成功标准
- 教师能清晰查看当前队伍、当前阶段、以及对应的倒计时；界面简洁无冗余。
- 支持“下一环节”和“下一组”两种导航：
  - 下一环节：按顺序从 PRESENTING -> JURY -> FINISHED 进行状态切换。
  - 下一组：切换到下一队伍，并将阶段重置为 PRESENTING，同时重新应用默认倒计时。
- 倒计时在进入对应阶段时自动加载默认值（Presenting 600s，Scoring 60s），并可手动重置回默认值。
- 全部 API 调用遵循现有 defenseAPI 约定，错误情况有友好提示。

## 工作范围 (IN/OUT)
- IN: 教师端的“Defense Live”相关改造，新增或重用页面组件以实现上述 5 个功能点；尽量复用现有后端接口。 
- OUT: 不进行后端数据模型变更或新增全新接口的实现细节，仅对前端表现层进行改造，必要时在计划阶段标注供后续迭代。

## 技术与实现要点
- 组件设计：定义一个 DefenseTeacherConsole.vue，放置在 frontend/src/views，路由为 /defense/teacher-console（可选集成到现有 DefenseLive 的教师模式）。
- 数据源：现有 defenseAPI：getSchedule/getTeams/getSession/startTimer/stopTimer/changeStage/nextTeam 等，确保能取得当前 schedule、当前队伍、当前阶段、计时状态。
- 计时逻辑：
  - Presenting Timer: 初始值 600 秒，进入 PRESENTING 时启动。
  - Scoring Timer: 初始值 60 秒，进入 JURY 时启动。
  - 提供统一的“重置为默认值”快捷按钮，便于教师快速重新开始计时。
- UI 设计：5 区域分布：查看队伍、倒计时控制台、下一个环节、下一组、当前阶段。
- 行为约束：
  - 下一环节仅在当前阶段允许时可用。
  - 下一组在最后一组后应禁用或显示完成状态。
  - 计时器在阶段切换时自动更新为对应阶段的默认值。
- 错误处理与 UX：网络错误/接口异常时给出清晰提示，确保界面不会卡死。

## 任务分解 (Waves)
- Wave 1: 设计数据契约与界面草图
  - 确定需要的字段：scheduleId、currentTeamIndex、currentStage、teams、session、timerState 等。
- Wave 2: 组件原型与路由
  - 新增 DefenseTeacherConsole.vue 与路由 /defense/teacher-console（或在 DefenseLive 中开关式组件）。
- Wave 3: 时间逻辑实现
  - 实现 Presenting/Scoring 两个计时器及默认值加载逻辑。
- Wave 4: 行为实现
  - Next Stage、Next Group、View Teams 的点击绑定与后端交互。
- Wave 5: 错误处理与边界测试
  - 空队列、阶段边界、接口失败等场景。
- Wave 6: QA 与验收
  - Happy path、边界路径、性能与响应性测试。

## 计划的产出物
- DefenseTeacherConsole.vue：实现核心 UI 与逻辑。
- 路由注册：/defense/teacher-console（以后可替换为现有 DefenseLive 的子路由）
- 更新文档与注释，确保下一轮迭代可快速扩展。

## 验收准则 (Acceptance Criteria)
- 界面显示 5 区域：查看队伍、倒计时控制台、下一个环节、下一组、当前阶段。
- Presenting 定时器默认 600 秒，评分定时器默认 60 秒，且进入对应阶段时自动启动。
- 点击“下一环节”可将阶段在 PRESENTING -> JURY -> FINISHED 之间切换；FINISHED 时禁用或提示完成。
- 点击“下一组”切换到下一队伍，若无下一组则禁用；切换后将阶段重置为 PRESENTING，计时器也重置为默认值。
- “查看队伍”区域能显示当前队伍及其状态，当前队伍高亮。
- 所有调用后端的行为都提供错误处理与用户提示。

## QA 场景（示例）
- Happy path
  1) 打开教师控制台，看到初始队列和当前组信息。
  2) 点击开始呈现，Presenting 计时器自动启动并显示 10:00。
  3) 点击“下一环节”，切换到 JURY，计时器切换为 1:00 并启动。
  4) 点击“下一组”，切换到下一组的队伍，阶段重置为 PRESENTING，计时器回到 10:00。
- Edge / 边界
  1) 当只有一组时，Next Group 应禁用并显示完成状态。
  2) API 调用失败时，界面显示友好错误信息且保持当前状态。

## 变更影响与回退策略
- 如果新控件未能稳定，计划在两次迭代内回滚至现有 DefenseLive/vue 的核心实现。

Plan generated and ready to implement. Plan saved to .sisyphus/plans/defense-teacher-console.md
