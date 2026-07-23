from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid

from app import auth, schemas, models
from app.database import get_db

router = APIRouter(prefix="/projects", tags=["projects"])

@router.get("/clients", response_model=List[schemas.ClientOut])
async def get_clients(
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(models.Client)
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/", response_model=List[schemas.ProjectOut])
async def get_projects(
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    # RLS handles tenant isolation automatically!
    # We just need to handle Role-Based Access Control (RBAC) within the tenant.
    
    query = select(models.Project)
    
    if tenant_user.role == "client_user":
        # Clients only see projects belonging to their organization
        query = query.filter(models.Project.client_id == tenant_user.client_id)
    elif tenant_user.role == "agency_member":
        # Members only see projects they are assigned to
        query = query.join(models.ProjectMember).filter(models.ProjectMember.user_id == tenant_user.user_id)
    # agency_admin sees all projects in the tenant (no extra filter needed)
    
    result = await db.execute(query)
    return result.scalars().all()

@router.post("/", response_model=schemas.ProjectOut)
async def create_project(
    project_in: schemas.ProjectCreate,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    if tenant_user.role != "agency_admin":
        raise HTTPException(status_code=403, detail="Only agency admins can create projects")
        
    new_project = models.Project(
        tenant_id=tenant_user.tenant_id,
        client_id=project_in.client_id,
        name=project_in.name,
        description=project_in.description
    )
    db.add(new_project)
    await db.commit()
    await db.refresh(new_project)
    return new_project

@router.get("/{project_id}/dashboard", response_model=schemas.DashboardMetrics)
async def get_project_dashboard(
    project_id: uuid.UUID,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify project access
    proj_result = await db.execute(select(models.Project).filter(models.Project.id == project_id))
    project = proj_result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if tenant_user.role == "client_user" and project.client_id != tenant_user.client_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    # Base tasks query
    tasks_query = select(models.Task).filter(models.Task.project_id == project_id)
    if tenant_user.role == "client_user":
        tasks_query = tasks_query.filter(models.Task.is_internal == False)

    tasks_result = await db.execute(tasks_query)
    tasks = tasks_result.scalars().all()

    metrics = {
        "total_tasks": len(tasks),
        "todo_tasks": sum(1 for t in tasks if t.status == "TODO"),
        "in_progress_tasks": sum(1 for t in tasks if t.status == "IN_PROGRESS"),
        "done_tasks": sum(1 for t in tasks if t.status == "DONE"),
        "total_hours_logged": 0.0
    }

    # Base time query - hours logged on these tasks
    if tasks:
        task_ids = [t.id for t in tasks]
        time_query = select(models.TimeEntry).filter(models.TimeEntry.task_id.in_(task_ids))
        time_result = await db.execute(time_query)
        time_entries = time_result.scalars().all()
        metrics["total_hours_logged"] = sum(te.duration_minutes for te in time_entries) / 60.0

    return metrics

@router.delete("/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_project_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    tenant_user: models.TenantUser = Depends(auth.get_current_tenant_user),
    db: AsyncSession = Depends(get_db)
):
    # Only agency admins can remove members
    if tenant_user.role != "agency_admin":
        raise HTTPException(status_code=403, detail="Only agency admins can manage project members")

    # Verify project exists
    proj_result = await db.execute(select(models.Project).filter(models.Project.id == project_id))
    project = proj_result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Remove the member from the project_members table
    member_result = await db.execute(
        select(models.ProjectMember)
        .filter(models.ProjectMember.project_id == project_id, models.ProjectMember.user_id == user_id)
    )
    member = member_result.scalars().first()
    if member:
        await db.delete(member)
        
        # EDGE CASE RESOLUTION: Removing a team member mid-task
        # We must explicitly unassign any active tasks assigned to this user in this project.
        tasks_result = await db.execute(
            select(models.Task).filter(models.Task.project_id == project_id, models.Task.assignee_id == user_id)
        )
        assigned_tasks = tasks_result.scalars().all()
        for task in assigned_tasks:
            task.assignee_id = None
            
        await db.commit()
    
    return None
