from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from backend.app.models.models import SysUser, ScoreRule, ScoreRecord, get_db, EduClass, EduClassStudent
from backend.app.routers.auth import get_current_user
from backend.app.models.models import CxLearningRecord, DefenseFlow, ResProjectWork

router = APIRouter(prefix="/api/v1/scores", tags=["成绩考核"])


# ==================== Pydantic Models ====================
class ScoreRuleResponse(BaseModel):
    class_id: int
    weight_checkin: float
    weight_cx_task: float
    weight_defense: float
    updated_at: datetime


class ScoreRuleUpdate(BaseModel):
    weight_checkin: float
    weight_cx_task: float
    weight_defense: float


class StudentScoreResponse(BaseModel):
    record_id: int
    student_id: int
    student_name: str
    student_number: str
    base_checkin_score: float
    base_cx_task_score: float
    base_defense_score: float
    computed_total: float


class ScoreUpdateRequest(BaseModel):
    base_checkin_score: Optional[float] = None
    base_cx_task_score: Optional[float] = None
    base_defense_score: Optional[float] = None


# ==================== 工具函数 ====================
def calculate_total_score(record: ScoreRecord, rule: ScoreRule) -> float:
    """根据权重计算总评"""
    total = (
        (record.base_checkin_score or 0) * float(rule.weight_checkin or 0) +
        (record.base_cx_task_score or 0) * float(rule.weight_cx_task or 0) +
        (record.base_defense_score or 0) * float(rule.weight_defense or 0)
    )
    return round(total, 2)


def _is_sqlite(db: Session) -> bool:
    return getattr(getattr(db, "bind", None), "dialect", None) is not None and db.bind.dialect.name == "sqlite"


def _next_id(db: Session, model) -> int:
    current = db.query(func.max(model.id)).scalar()
    return (current or 0) + 1


# ==================== API接口 ====================
@router.get("/rules/{class_id}", response_model=ScoreRuleResponse)
def get_score_rule(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取班级成绩算分规则"""
    rule = db.query(ScoreRule).filter(ScoreRule.class_id == class_id).first()
    if not rule:
        # 返回默认规则
        return ScoreRuleResponse(
            class_id=class_id,
            weight_checkin=0.20,
            weight_cx_task=0.30,
            weight_defense=0.50,
            updated_at=datetime.now()
        )

    return ScoreRuleResponse(
        class_id=rule.class_id,
        weight_checkin=float(rule.weight_checkin),
        weight_cx_task=float(rule.weight_cx_task),
        weight_defense=float(rule.weight_defense),
        updated_at=rule.updated_at
    )


@router.put("/rules/{class_id}")
def update_score_rule(
    class_id: int,
    rule_data: ScoreRuleUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """教师修改成绩算分比例"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    rule = db.query(ScoreRule).filter(ScoreRule.class_id == class_id).first()
    if not rule:
        rule = ScoreRule(
            class_id=class_id,
            weight_checkin=rule_data.weight_checkin,
            weight_cx_task=rule_data.weight_cx_task,
            weight_defense=rule_data.weight_defense
        )
        db.add(rule)
    else:
        rule.weight_checkin = rule_data.weight_checkin
        rule.weight_cx_task = rule_data.weight_cx_task
        rule.weight_defense = rule_data.weight_defense
        rule.updated_at = datetime.now()

    db.commit()

    # 重新计算所有学生成绩
    class_students = db.query(EduClassStudent).filter(EduClassStudent.class_id == class_id).all()
    for cs in class_students:
        record = db.query(ScoreRecord).filter(
            ScoreRecord.student_id == cs.student_id,
            ScoreRecord.class_id == class_id
        ).first()
        if record:
            record.computed_total = calculate_total_score(record, rule)
            record.last_modified_by = current_user.id

    db.commit()

    return {"message": "规则更新成功，成绩已重新计算"}


def _get_score_records_internal(db: Session, class_id: int, current_user: SysUser) -> List[StudentScoreResponse]:
    """内部函数：获取班级成绩列表"""
    edu_class = db.query(EduClass).filter(EduClass.id == class_id).first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在")

    if current_user.role == "STUDENT":
        is_in_class = db.query(EduClassStudent).filter(
            EduClassStudent.class_id == class_id,
            EduClassStudent.student_id == current_user.id
        ).first()
        if not is_in_class:
            raise HTTPException(status_code=403, detail="无权访问该班级成绩")
        student_ids = [current_user.id]
    else:
        # TEACHER 或 ADMIN 可以访问
        class_students = db.query(EduClassStudent).filter(EduClassStudent.class_id == class_id).all()
        student_ids = [cs.student_id for cs in class_students]

    if not student_ids:
        return []

    rule = db.query(ScoreRule).filter(ScoreRule.class_id == class_id).first()
    if not rule:
        rule = ScoreRule(
            class_id=class_id,
            weight_checkin=0.20,
            weight_cx_task=0.30,
            weight_defense=0.50
        )

    result = []
    created_any = False
    for student_id in student_ids:
        student = db.query(SysUser).filter(SysUser.id == student_id).first()
        if not student:
            continue

        record = db.query(ScoreRecord).filter(
            ScoreRecord.student_id == student_id,
            ScoreRecord.class_id == class_id
        ).first()

        if not record:
            cx_record = db.query(CxLearningRecord).filter(
                CxLearningRecord.student_id == student_id,
                CxLearningRecord.class_id == class_id
            ).first()

            base_checkin = cx_record.checkin_count * 5 if cx_record else 0
            base_cx_task = float(cx_record.quiz_avg_score) if cx_record and cx_record.quiz_avg_score else 0

            defense = db.query(DefenseFlow).join(ResProjectWork).filter(
                ResProjectWork.class_id == class_id
            ).first()
            base_defense = float(defense.final_score) if defense and defense.final_score else 0

            record = ScoreRecord(
                student_id=student_id,
                class_id=class_id,
                base_checkin_score=base_checkin,
                base_cx_task_score=base_cx_task,
                base_defense_score=base_defense,
                computed_total=0
            )
            if _is_sqlite(db):
                record.id = _next_id(db, ScoreRecord)
            record.computed_total = calculate_total_score(record, rule)
            record.last_modified_by = current_user.id
            record.updated_at = datetime.now()
            db.add(record)
            db.flush()
            created_any = True

        result.append(StudentScoreResponse(
            record_id=record.id,
            student_id=student.id,
            student_name=student.real_name,
            student_number=student.username,
            base_checkin_score=float(record.base_checkin_score or 0),
            base_cx_task_score=float(record.base_cx_task_score or 0),
            base_defense_score=float(record.base_defense_score or 0),
            computed_total=float(record.computed_total or 0)
        ))

    if created_any:
        db.commit()

    return result


@router.get("/records/{class_id}", response_model=List[StudentScoreResponse])
def get_score_records(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取全班成绩大表"""
    return _get_score_records_internal(db, class_id, current_user)


@router.put("/records/{record_id}/base")
def update_student_base_score(
    record_id: int,
    score_data: ScoreUpdateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """教师微调单项得分"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    record = db.query(ScoreRecord).filter(ScoreRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="成绩记录不存在")

    # 数据隔离：验证教师是否教授该学生所在班级
    if current_user.role == "TEACHER":
        student = db.query(SysUser).join(EduClassStudent).join(EduClass).filter(
            SysUser.id == record.student_id,
            EduClassStudent.student_id == SysUser.id,
            EduClass.id == EduClassStudent.class_id,
            EduClass.teacher_id == current_user.id
        ).first()
        if not student:
            raise HTTPException(status_code=403, detail="无权修改此学生成绩")

    if score_data.base_checkin_score is not None:
        record.base_checkin_score = score_data.base_checkin_score
    if score_data.base_cx_task_score is not None:
        record.base_cx_task_score = score_data.base_cx_task_score
    if score_data.base_defense_score is not None:
        record.base_defense_score = score_data.base_defense_score

    # 重新计算总分
    rule = db.query(ScoreRule).filter(ScoreRule.class_id == record.class_id).first()
    if rule:
        record.computed_total = calculate_total_score(record, rule)

    record.last_modified_by = current_user.id
    record.updated_at = datetime.now()

    db.commit()

    return {"message": "成绩更新成功", "computed_total": record.computed_total}


class ClassStatsResponse(BaseModel):
    student_count: int = 0
    avg_score: float = 0.0
    pass_rate: float = 0.0


@router.get("/class/{class_id}", response_model=List[StudentScoreResponse])
def get_class_score(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取班级成绩列表"""
    return _get_score_records_internal(db, class_id, current_user)


@router.get("/class/{class_id}/stats", response_model=ClassStatsResponse)
def get_class_stats(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取班级统计数据"""
    records = _get_score_records_internal(db, class_id, current_user)
    
    if not records:
        return ClassStatsResponse(student_count=0, avg_score=0.0, pass_rate=0.0)
    
    student_count = len(records)
    total_score = sum(r.computed_total for r in records)
    avg_score = round(total_score / student_count, 2) if student_count > 0 else 0.0
    pass_count = sum(1 for r in records if r.computed_total >= 60)
    pass_rate = round(pass_count / student_count * 100, 1) if student_count > 0 else 0.0
    
    return ClassStatsResponse(
        student_count=student_count,
        avg_score=avg_score,
        pass_rate=pass_rate
    )


@router.get("/my/{class_id}", response_model=StudentScoreResponse)
def get_my_score(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取当前学生的成绩"""
    records = _get_score_records_internal(db, class_id, current_user)
    for r in records:
        if r.student_id == current_user.id:
            return r
    raise HTTPException(status_code=404, detail="未找到成绩记录")
