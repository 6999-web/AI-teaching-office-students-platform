from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from backend.app.models.models import SysUser, CxLearningRecord, EduClass, get_db
from backend.app.routers.auth import get_current_user, get_current_user_optional

router = APIRouter(prefix="/api/v1/chaoxing", tags=["超星数据集成"])


# ==================== Pydantic Models ====================
class ChaoXingRecordResponse(BaseModel):
    student_id: int
    student_name: str
    video_duration_min: int
    task_completion_rate: float
    quiz_avg_score: float
    checkin_count: int
    sync_time: datetime


class ChaoXingMaterialResponse(BaseModel):
    id: int
    chapter_name: str
    url: str


class SyncTriggerResponse(BaseModel):
    status: str
    message: str
    synced_count: int


# ==================== API接口 ====================
@router.post("/sync/trigger")
def trigger_sync(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """教师手动触发立刻拉取超星最新数据"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    # TODO: 实现实际调用超星API的逻辑
    # 这里返回模拟数据
    return SyncTriggerResponse(
        status="success",
        message=f"班级 {class_id} 数据同步完成",
        synced_count=30
    )


@router.get("/records/{class_id}", response_model=List[ChaoXingRecordResponse])
def get_learning_records(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """获取班级同学的日常学习进度与签到情况"""
    if not current_user:
        return []

    edu_class = db.query(EduClass).filter(EduClass.id == class_id).first()
    if not edu_class:
        raise HTTPException(status_code=404, detail="班级不存在")

    query = db.query(CxLearningRecord).filter(CxLearningRecord.class_id == class_id)
    if current_user.role == "STUDENT":
        query = query.filter(CxLearningRecord.student_id == current_user.id)
    # TEACHER 或 ADMIN 可以查看所有学生记录

    class_students = query.all()

    result = []
    for record in class_students:
        student = db.query(SysUser).filter(SysUser.id == record.student_id).first()
        if student:
            result.append(ChaoXingRecordResponse(
                student_id=record.student_id,
                student_name=student.real_name,
                video_duration_min=record.video_duration_min,
                task_completion_rate=float(record.task_completion_rate or 0),
                quiz_avg_score=float(record.quiz_avg_score or 0),
                checkin_count=record.checkin_count,
                sync_time=record.sync_time
            ))
    return result


@router.get("/materials/{course_id}", response_model=List[ChaoXingMaterialResponse])
def get_course_materials(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[SysUser] = Depends(get_current_user_optional)
):
    """拉取超星的课件大纲链接"""
    # TODO: 实际从超星API获取
    # 模拟数据
    return [
        {"id": 1, "chapter_name": "第一章：人工智能概述", "url": "https://chaoxing.com/course/1/chapter/1"},
        {"id": 2, "chapter_name": "第二章：机器学习基础", "url": "https://chaoxing.com/course/1/chapter/2"},
        {"id": 3, "chapter_name": "第三章：深度学习入门", "url": "https://chaoxing.com/course/1/chapter/3"},
    ]
