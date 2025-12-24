"""
Task schemas
"""
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class TaskStatus(str, Enum):
    """Task status enum"""
    TODO = "todo"
    IN_PROGRESS = "in-progress"
    REVIEW = "review"
    DONE = "done"
    BLOCKED = "blocked"


class TaskPriority(str, Enum):
    """Task priority enum"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


# Base schemas
class TaskBase(BaseModel):
    """Base task schema"""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    progress: int = Field(default=0, ge=0, le=100)
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    estimated_hours: Optional[float] = Field(None, ge=0)
    project_id: Optional[int] = None
    assigned_to: Optional[int] = None
    tags: Optional[List[str]] = None


class TaskCreate(TaskBase):
    """Schema for creating task"""
    pass


class TaskUpdate(BaseModel):
    """Schema for updating task"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    progress: Optional[int] = Field(None, ge=0, le=100)
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    estimated_hours: Optional[float] = Field(None, ge=0)
    actual_hours: Optional[float] = Field(None, ge=0)
    assigned_to: Optional[int] = None
    tags: Optional[List[str]] = None


# Response schemas
class TaskResponse(TaskBase):
    """Task response"""
    id: int
    actual_hours: Optional[float] = None
    completed_at: Optional[datetime] = None
    created_by: Optional[int] = None
    creator_name: Optional[str] = None
    assignee_name: Optional[str] = None
    project_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}


class TaskList(BaseModel):
    """Task list item"""
    id: int
    title: str
    status: TaskStatus
    priority: TaskPriority
    progress: int
    due_date: Optional[date] = None
    assigned_to: Optional[int] = None
    assignee_name: Optional[str] = None
    project_id: Optional[int] = None
    project_name: Optional[str] = None
    tags: Optional[List[str]] = None
    created_at: datetime
    
    model_config = {"from_attributes": True}


class TaskDetailResponse(TaskResponse):
    """Task detail with additional info"""
    comment_count: int = 0
    file_count: int = 0
    
    model_config = {"from_attributes": True}


# Kanban board schemas
class KanbanColumn(BaseModel):
    """Kanban column"""
    status: TaskStatus
    tasks: List[TaskList]
    count: int


class KanbanBoard(BaseModel):
    """Kanban board response"""
    columns: List[KanbanColumn]
    project_id: Optional[int] = None
