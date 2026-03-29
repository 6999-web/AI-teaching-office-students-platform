# Read the file
with open('backend/app/routers/defense.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add pydantic model for invite if not exists
# Find where to insert - before get_juries function
insert_code = '''# ==================== 邀请管理 ====================
@router.get("/schedules/{schedule_id}/invites")
def get_invites(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """获取受邀老师列表"""
    invites = db.query(DefenseScheduleInvitee).filter(
        DefenseScheduleInvitee.schedule_id == schedule_id
    ).all()

    result = []
    for inv in invites:
        user = db.query(SysUser).filter(SysUser.id == inv.user_id).first()
        result.append({
            "id": inv.id,
            "schedule_id": inv.schedule_id,
            "user_id": inv.user_id,
            "user_name": user.real_name if user else f"用户{inv.user_id}",
            "created_at": inv.created_at.isoformat() if inv.created_at else None
        })

    return result


@router.post("/schedules/{schedule_id}/invites")
def create_invite(
    schedule_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """邀请老师参与答辩"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    schedule = db.query(DefenseSchedule).filter(DefenseSchedule.id == schedule_id).first()
    if not schedule:
        raise HTTPException(status_code=404, detail="答辩安排不存在")

    user_id = data.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="请选择要邀请的老师")

    # 检查是否已经邀请
    existing = db.query(DefenseScheduleInvitee).filter(
        DefenseScheduleInvitee.schedule_id == schedule_id,
        DefenseScheduleInvitee.user_id == user_id
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="该老师已被邀请")

    # 创建邀请
    invite = DefenseScheduleInvitee(
        schedule_id=schedule_id,
        user_id=user_id
    )
    db.add(invite)
    db.commit()

    return {"status": "success", "message": "邀请成功", "id": invite.id}


@router.delete("/invites/{invite_id}")
def delete_invite(
    invite_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user)
):
    """取消邀请"""
    if current_user.role not in ["TEACHER", "ADMIN"]:
        raise HTTPException(status_code=403, detail="权限不足")

    invite = db.query(DefenseScheduleInvitee).filter(DefenseScheduleInvitee.id == invite_id).first()
    if not invite:
        raise HTTPException(status_code=404, detail="邀请记录不存在")

    db.delete(invite)
    db.commit()

    return {"status": "success", "message": "取消邀请成功"}


'''

# Insert before get_juries
old_text = '''@router.get("/schedules/{schedule_id}/juries")
def get_juries('''

new_text = insert_code + '''@router.get("/schedules/{schedule_id}/juries")
def get_juries('''

content = content.replace(old_text, new_text)

# Write the file
with open('backend/app/routers/defense.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("done")
