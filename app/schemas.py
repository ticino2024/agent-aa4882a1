"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field, ConfigDict

from app.models import TaskStatus, TaskPriority


# User Schemas
class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    username: str
    full_name: Optional[str] = None


class UserCreate(UserBase):
    """User creation schema."""
    password: str = Field(..., min_length=8)


class UserUpdate(BaseModel):
    """User update schema."""
    email: Optional[EmailStr] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    password: Optional[str] = Field(None, min_length=8)


class UserResponse(UserBase):
    """User response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime


# Authentication Schemas
class Token(BaseModel):
    """Token response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Token data schema."""
    user_id: Optional[int] = None


# Project Schemas
class ProjectBase(BaseModel):
    """Base project schema."""
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None


class ProjectCreate(ProjectBase):
    """Project creation schema."""
    pass


class ProjectUpdate(BaseModel):
    """Project update schema."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ProjectResponse(ProjectBase):
    """Project response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProjectDetailResponse(ProjectResponse):
    """Detailed project response with members."""
    members: List[UserResponse] = []
    task_count: Optional[int] = None


# Task Schemas
class TaskBase(BaseModel):
    """Base task schema."""
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    deadline: Optional[datetime] = None


class TaskCreate(TaskBase):
    """Task creation schema."""
    project_id: int
    assignee_ids: Optional[List[int]] = []


class TaskUpdate(BaseModel):
    """Task update schema."""
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    deadline: Optional[datetime] = None
    position: Optional[int] = None
    assignee_ids: Optional[List[int]] = None


class TaskResponse(TaskBase):
    """Task response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    creator_id: Optional[int]
    position: int
    created_at: datetime
    updated_at: datetime


class TaskDetailResponse(TaskResponse):
    """Detailed task response with relationships."""
    assignees: List[UserResponse] = []
    comment_count: Optional[int] = None


# Comment Schemas
class CommentBase(BaseModel):
    """Base comment schema."""
    content: str = Field(..., min_length=1)


class CommentCreate(CommentBase):
    """Comment creation schema."""
    task_id: int


class CommentUpdate(BaseModel):
    """Comment update schema."""
    content: str = Field(..., min_length=1)


class CommentResponse(CommentBase):
    """Comment response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    author_id: Optional[int]
    created_at: datetime
    updated_at: datetime


# Notification Schemas
class NotificationBase(BaseModel):
    """Base notification schema."""
    title: str
    message: str


class NotificationCreate(NotificationBase):
    """Notification creation schema."""
    user_id: int


class NotificationResponse(NotificationBase):
    """Notification response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    is_read: bool
    created_at: datetime


# AI Agent Schemas
class AgentMessage(BaseModel):
    """Agent message schema."""
    message: str
    session_id: Optional[str] = None
    context: Optional[dict] = None


class AgentResponse(BaseModel):
    """Agent response schema."""
    response: str
    session_id: str
    metadata: Optional[dict] = None


class AgentStreamChunk(BaseModel):
    """Agent streaming response chunk."""
    content: str
    is_final: bool = False


# Kanban Board Schemas
class KanbanColumn(BaseModel):
    """Kanban column schema."""
    status: TaskStatus
    tasks: List[TaskResponse]


class KanbanBoard(BaseModel):
    """Kanban board schema."""
    project_id: int
    columns: List[KanbanColumn]
