"""
Project schemas
"""
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class ProjectStatus(str, Enum):
    """Project status enum"""
    ACTIVE = "active"
    ON_HOLD = "on-hold"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class ProjectPriority(str, Enum):
    """Project priority enum"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class MemberRole(str, Enum):
    """Project member role enum"""
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


# Base schemas
class ProjectBase(BaseModel):
    """Base project schema"""
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    status: ProjectStatus = ProjectStatus.ACTIVE
    priority: ProjectPriority = ProjectPriority.MEDIUM
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    budget: Optional[float] = Field(None, ge=0)


class ProjectCreate(ProjectBase):
    """Schema for creating project"""
    pass


class ProjectUpdate(BaseModel):
    """Schema for updating project"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[ProjectStatus] = None
    priority: Optional[ProjectPriority] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    budget: Optional[float] = Field(None, ge=0)
    spent: Optional[float] = Field(None, ge=0)


# Response schemas
class ProjectMemberResponse(BaseModel):
    """Project member response"""
    id: int
    user_id: int
    user_name: str
    user_email: str
    user_avatar: Optional[str] = None
    role: MemberRole
    joined_at: datetime
    
    model_config = {"from_attributes": True}


class ProjectResponse(ProjectBase):
    """Project response"""
    id: int
    spent: float
    created_by: Optional[int] = None
    creator_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}


class ProjectDetailResponse(ProjectResponse):
    """Project detail with members"""
    members: List[ProjectMemberResponse] = []
    task_count: int = 0
    completed_tasks: int = 0
    
    model_config = {"from_attributes": True}


class ProjectList(BaseModel):
    """Project list item"""
    id: int
    name: str
    code: str
    status: ProjectStatus
    priority: ProjectPriority
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    budget: Optional[float] = None
    spent: float
    created_at: datetime
    
    model_config = {"from_attributes": True}


# Project member operations
class ProjectMemberAdd(BaseModel):
    """Add member to project"""
    user_id: int
    role: MemberRole = MemberRole.MEMBER


class ProjectMemberUpdate(BaseModel):
    """Update project member role"""
    role: MemberRole
