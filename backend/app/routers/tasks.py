from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid
from datetime import datetime

from app import auth, schemas, models
from app.database import get_db

router = APIRouter(prefix="/tasks", tags=["tasks"])

async def get_task_or_404(task_id: uuid.UUID, db: AsyncSession, tenant_user: models.TenantUser):
    task_res = await db.execute(select(models.Task).filter(models.Task.id == task_id))
    task = task_res.scalars().first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if tenant_user.role == "client_user" and task.is_internal:
        raise HTTPException(status_code=403, detail="Forbidden")
    return task

@router.get("/", response_model=List[schemas.TaskOut])
async def get_tasks(
    project_id: uuid.UUID,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify project access first
    proj_result = await db.execute(select(models.Project).filter(models.Project.id == project_id))
    project = proj_result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if tenant_user.role == "client_user" and project.client_id != tenant_user.client_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    # Fetch tasks
    query = select(models.Task).filter(models.Task.project_id == project_id)
    
    # Internal content leaking to clients - handled here!
    if tenant_user.role == "client_user":
        query = query.filter(models.Task.is_internal == False)
        
    result = await db.execute(query)
    return result.scalars().all()

@router.post("/", response_model=schemas.TaskOut)
async def create_task(
    task_in: schemas.TaskCreate,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    if tenant_user.role == "client_user":
        raise HTTPException(status_code=403, detail="Clients cannot create tasks")

    # Verify project
    proj_result = await db.execute(select(models.Project).filter(models.Project.id == task_in.project_id))
    project = proj_result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    new_task = models.Task(
        tenant_id=tenant_user.tenant_id,
        project_id=task_in.project_id,
        title=task_in.title,
        description=task_in.description,
        status=task_in.status,
        priority=task_in.priority,
        assignee_id=task_in.assignee_id,
        due_date=task_in.due_date,
        is_internal=task_in.is_internal
    )
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)
    return new_task

@router.put("/{task_id}", response_model=schemas.TaskOut)
async def update_task(
    task_id: uuid.UUID,
    task_in: schemas.TaskBase,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    if tenant_user.role == "client_user":
        raise HTTPException(status_code=403, detail="Clients cannot update tasks directly")

    task = await get_task_or_404(task_id, db, tenant_user)
    
    task.title = task_in.title
    task.description = task_in.description
    task.status = task_in.status
    task.priority = task_in.priority
    task.assignee_id = task_in.assignee_id
    task.due_date = task_in.due_date
    task.is_internal = task_in.is_internal

    await db.commit()
    await db.refresh(task)
    return task

@router.get("/{task_id}/comments", response_model=List[schemas.CommentOut])
async def get_comments(
    task_id: uuid.UUID,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    task = await get_task_or_404(task_id, db, tenant_user)

    query = select(models.Comment).filter(models.Comment.task_id == task_id)
    if tenant_user.role == "client_user":
        query = query.filter(models.Comment.is_internal == False)
        
    result = await db.execute(query)
    return result.scalars().all()

@router.post("/{task_id}/comments", response_model=schemas.CommentOut)
async def create_comment(
    task_id: uuid.UUID,
    comment_in: schemas.CommentBase,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    task = await get_task_or_404(task_id, db, tenant_user)

    if tenant_user.role == "client_user" and comment_in.is_internal:
        raise HTTPException(status_code=403, detail="Clients cannot create internal comments")

    new_comment = models.Comment(
        tenant_id=tenant_user.tenant_id,
        task_id=task_id,
        author_id=tenant_user.user_id,
        content=comment_in.content,
        is_internal=comment_in.is_internal
    )
    db.add(new_comment)
    await db.commit()
    await db.refresh(new_comment)
    return new_comment

@router.get("/{task_id}/files", response_model=List[schemas.FileOut])
async def get_files(
    task_id: uuid.UUID,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    task = await get_task_or_404(task_id, db, tenant_user)
    
    query = select(models.File).filter(models.File.task_id == task_id)
    if tenant_user.role == "client_user":
        query = query.filter(models.File.is_internal == False)

    result = await db.execute(query)
    return result.scalars().all()

@router.post("/{task_id}/files", response_model=schemas.FileOut)
async def upload_file(
    task_id: uuid.UUID,
    file_in: schemas.FileBase,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    task = await get_task_or_404(task_id, db, tenant_user)

    if tenant_user.role == "client_user" and file_in.is_internal:
        raise HTTPException(status_code=403, detail="Clients cannot upload internal files")

    new_file = models.File(
        tenant_id=tenant_user.tenant_id,
        task_id=task_id,
        uploader_id=tenant_user.user_id,
        filename=file_in.filename,
        file_url=file_in.file_url,
        is_internal=file_in.is_internal,
        status="PENDING"
    )
    db.add(new_file)
    await db.commit()
    await db.refresh(new_file)
    return new_file

@router.put("/{task_id}/files/{file_id}/approve", response_model=schemas.FileOut)
async def approve_file(
    task_id: uuid.UUID,
    file_id: uuid.UUID,
    approval_in: schemas.FileApprove,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    task = await get_task_or_404(task_id, db, tenant_user)
    
    if tenant_user.role != "client_user":
        raise HTTPException(status_code=403, detail="Only clients can approve files")

    file_res = await db.execute(select(models.File).filter(models.File.id == file_id, models.File.task_id == task_id))
    task_file = file_res.scalars().first()
    
    if not task_file or task_file.is_internal:
        raise HTTPException(status_code=404, detail="File not found")

    if approval_in.status not in ["APPROVED", "NEEDS_CHANGES"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    task_file.status = approval_in.status
    await db.commit()
    await db.refresh(task_file)
    return task_file

@router.get("/{task_id}/time", response_model=List[schemas.TimeEntryOut])
async def get_time_entries(
    task_id: uuid.UUID,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    task = await get_task_or_404(task_id, db, tenant_user)

    # Typically time entries are internal, so block clients entirely
    if tenant_user.role == "client_user":
        raise HTTPException(status_code=403, detail="Clients cannot view time entries")

    query = select(models.TimeEntry).filter(models.TimeEntry.task_id == task_id)
    result = await db.execute(query)
    return result.scalars().all()

@router.post("/{task_id}/time", response_model=schemas.TimeEntryOut)
async def log_time(
    task_id: uuid.UUID,
    time_in: schemas.TimeEntryBase,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    task = await get_task_or_404(task_id, db, tenant_user)

    if tenant_user.role == "client_user":
        raise HTTPException(status_code=403, detail="Clients cannot log time")

    new_time = models.TimeEntry(
        tenant_id=tenant_user.tenant_id,
        task_id=task_id,
        user_id=tenant_user.user_id,
        duration_minutes=time_in.duration_minutes,
        note=time_in.note,
        date=time_in.date
    )
    db.add(new_time)
    await db.commit()
    await db.refresh(new_time)
    return new_time
