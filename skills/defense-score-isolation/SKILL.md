---
name: defense-score-isolation
description: 答辩系统评分数据隔离 - 修复多场次答辩时评分数据跨场次残留的问题。深刻教训：当创建新答辩场次或重新开始时，必须同时清除 final_score 和 DefenseJuryScore 评分记录，否则旧评分会显示在大屏上。
---

# 答辩系统评分数据隔离修复

## 问题描述

用户在创建新的答辩场次后，大屏上仍然显示之前场次的评分数据。即使新场次的路演还没开始，第2组的评分就已经出现在排行榜上。

### 核心症状
- 创建新schedule后，大屏显示旧场次的评分
- 第1组还在PRESENTING阶段，但第2组已有评分(64.3分)
- 刷新大屏后，旧的评分数据仍然存在

## 根本原因

**数据库中存在旧的 DefenseJuryScore 评分记录，这些记录指向当前session，但没有在适当时机清除。**

### 问题场景
1. 用户曾经在某schedule中评分过队伍
2. Session从FINISHED重置到PRESENTING，或者新建session
3. 代码只清除了 `final_score`，但没有删除 `DefenseJuryScore` 表中的旧评分记录
4. 大屏API返回排名时，这些旧评分被显示出来

## 修复方案

### 方案1: create_session 时清除旧评分

**文件**: `backend/app/routers/defense.py`

```python
@router.post("/schedules/{schedule_id}/session")
async def create_session(...):
    existing = db.query(DefenseSession).filter(
        DefenseSession.schedule_id == schedule_id
    ).first()
    
    if existing:
        if existing.stage == "FINISHED":
            # 清除旧评分
            db.query(DefenseTeam).filter(
                DefenseTeam.schedule_id == schedule_id
            ).update({"status": "PENDING", "final_score": None})
            db.commit()
            db.query(DefenseJuryScore).filter(
                DefenseJuryScore.session_id == existing.id
            ).delete(synchronize_session=False)
            db.commit()
        return get_session(existing.id, db, current_user)
    
    # 新建session时也要清除
    db.query(DefenseTeam).filter(
        DefenseTeam.schedule_id == schedule_id
    ).update({"status": "PENDING", "final_score": None})
    db.commit()
```

### 方案2: change_stage 时清除旧评分

当从FINISHED切换到PRESENTING时，清除所有评分：

```python
@router.post("/sessions/{session_id}/stage")
async def change_stage(session_id, stage: str, ...):
    old_stage = session.stage
    
    # 如果是从FINISHED重新开始路演，清除所有评分数据
    if old_stage == "FINISHED" and stage == "PRESENTING":
        db.query(DefenseTeam).filter(
            DefenseTeam.schedule_id == session.schedule_id
        ).update({"status": "PENDING", "final_score": None})
        db.commit()
        db.query(DefenseJuryScore).filter(
            DefenseJuryScore.session_id == session.id
        ).delete(synchronize_session=False)
        db.commit()
```

### 方案3: get_screen_data 时清除未评分队伍的旧评分

**核心修复** - PRESENTING/DEFENSE阶段只显示已评分队伍的分数：

```python
@router.get("/screen/{schedule_id}")
def get_screen_data(schedule_id, ...):
    # ... 获取session和teams ...
    
    for team in teams_for_ranking:
        # PRESENTING阶段: 清除未答辩队伍的旧评分
        if session.stage in ["PRESENTING", "DEFENSE"] and team.status in ["PENDING", "PRESENTING", "DEFENSE"]:
            db.query(DefenseJuryScore).filter(
                DefenseJuryScore.session_id == session.id,
                DefenseJuryScore.team_id == team.id
            ).delete(synchronize_session=False)
            db.commit()
            scores = []
        else:
            scores = scores_by_team.get(team.id, [])
```

## 数据模型参考

### DefenseTeam 表
```python
class DefenseTeam(Base):
    __tablename__ = "defense_team"
    
    id = Column(Integer, primary_key=True)
    schedule_id = Column(Integer, ForeignKey("defense_schedule.id"))
    team_number = Column(Integer)
    work_title = Column(String)
    status = Column(String)  # PENDING, PRESENTING, DEFENSE, SCORED, FINISHED
    final_score = Column(DECIMAL(5, 2))  # 最终得分，需要手动清除
```

### DefenseJuryScore 表
```python
class DefenseJuryScore(Base):
    __tablename__ = "defense_jury_score"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("defense_session.id"))
    team_id = Column(Integer, ForeignKey("defense_team.id"))
    jury_id = Column(Integer)
    score = Column(DECIMAL(5, 2))
    # 关键: 删除session时必须同时删除这些评分记录
```

## 关键教训

1. **两个字段都要清除**: 
   - `DefenseTeam.final_score` (最终得分)
   - `DefenseJuryScore` 表中的所有评分记录

2. **三个关键时机**:
   - `create_session`: 创建新session时
   - `change_stage`: session阶段切换时(FINISHED→PRESENTING)
   - `get_screen_data`: 返回大屏数据时(PRESENTING阶段清除未评分队伍)

3. **PRESENTING阶段的特殊处理**:
   - 当前正在答辩的队伍及其之后的队伍都不应该有评分
   - 发现旧评分时自动清除，防止显示错误数据

4. **SQL隔离**: 确保查询使用正确的 `session_id` 和 `schedule_id` 进行过滤

## 测试验证

### 测试用例1: 新建答辩场次
1. 创建新schedule
2. 添加teams
3. 点击"开启答辩"
4. 查看大屏: 评分列表应该为空

### 测试用例2: 重新开始已完成的答辩
1. 答辩状态设为FINISHED
2. 点击"开启答辩"重新开始
3. 查看大屏: 旧评分应该被清除

### 测试用例3: 跨场次数据隔离
1. Schedule A完成答辩，有评分
2. 创建Schedule B
3. 开启Schedule B的答辩
4. 查看大屏: 不应该显示Schedule A的评分