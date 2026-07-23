from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import date, datetime
import uuid

class UserBase(BaseModel):
    email: EmailStr
    name: str

class UserCreate(UserBase):
    password: str

class UserOut(UserBase):
    id: uuid.UUID

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[str] = None

class TenantBase(BaseModel):
    name: str

class TenantOut(TenantBase):
    id: uuid.UUID

class ClientBase(BaseModel):
    name: str

class ClientCreate(ClientBase):
    pass

class ClientOut(ClientBase):
    id: uuid.UUID
    tenant_id: uuid.UUID

class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    client_id: uuid.UUID

class ProjectCreate(ProjectBase):
    pass

class ProjectOut(ProjectBase):
    id: uuid.UUID
    tenant_id: uuid.UUID

class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: str = "TODO"
    priority: str = "MEDIUM"
    assignee_id: Optional[uuid.UUID] = None
    due_date: Optional[date] = None
    is_internal: bool = False

class TaskCreate(TaskBase):
    project_id: uuid.UUID

class TaskOut(TaskBase):
    id: uuid.UUID
    tenant_id: uuid.UUID
    project_id: uuid.UUID

class CommentBase(BaseModel):
    content: str
    is_internal: bool = False

class CommentCreate(CommentBase):
    task_id: uuid.UUID

class CommentOut(CommentBase):
    id: uuid.UUID
    tenant_id: uuid.UUID
    task_id: uuid.UUID
    author_id: uuid.UUID
    author: Optional[UserOut] = None

class TimeEntryBase(BaseModel):
    duration_minutes: int
    note: Optional[str] = None
    date: date

class TimeEntryCreate(TimeEntryBase):
    task_id: uuid.UUID

class TimeEntryOut(TimeEntryBase):
    id: uuid.UUID
    tenant_id: uuid.UUID
    task_id: uuid.UUID
    user_id: uuid.UUID

class InviteBase(BaseModel):
    email: EmailStr
    role: str
    client_id: Optional[uuid.UUID] = None

class InviteCreate(InviteBase):
    pass

class InviteOut(InviteBase):
    id: uuid.UUID
    tenant_id: uuid.UUID
    status: str

class FileBase(BaseModel):
    filename: str
    file_url: str
    is_internal: bool = False

class FileCreate(FileBase):
    task_id: uuid.UUID

class FileOut(FileBase):
    id: uuid.UUID
    tenant_id: uuid.UUID
    task_id: uuid.UUID
    uploader_id: uuid.UUID
    status: str

class FileApprove(BaseModel):
    status: str # "APPROVED" or "NEEDS_CHANGES"

class DashboardMetrics(BaseModel):
    total_tasks: int
    todo_tasks: int
    in_progress_tasks: int
    done_tasks: int
    total_hours_logged: float
