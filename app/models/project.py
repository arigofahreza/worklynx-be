"""
Project models - handles projects and project members
"""
from datetime import datetime, date
from typing import List, TYPE_CHECKING
from sqlalchemy import String, Integer, Text, TIMESTAMP, Date, DECIMAL, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.task import Task
    from app.models.calendar import CalendarEvent
    from app.models.file import FileItem


class Project(Base):
    """Project model"""
    __tablename__ = "projects"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Basic info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Status
    status: Mapped[str] = mapped_column(
        String(50),
        default="active",
        nullable=False,
        index=True
    )
    priority: Mapped[str] = mapped_column(
        String(50),
        default="medium",
        nullable=False
    )
    
    # Dates
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    
    # Budget
    budget: Mapped[float | None] = mapped_column(DECIMAL(15, 2))
    spent: Mapped[float] = mapped_column(DECIMAL(15, 2), default=0)
    
    # Relations
    created_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True
    )
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Constraints
    __table_args__ = (
        CheckConstraint("status IN ('active', 'on-hold', 'completed', 'archived')", name="check_project_status"),
        CheckConstraint("priority IN ('low', 'medium', 'high', 'urgent')", name="check_project_priority"),
    )
    
    # Relationships
    creator: Mapped["User"] = relationship(
        "User",
        back_populates="created_projects",
        foreign_keys=[created_by]
    )
    
    members: Mapped[List["ProjectMember"]] = relationship(
        "ProjectMember",
        back_populates="project",
        cascade="all, delete-orphan"
    )
    
    tasks: Mapped[List["Task"]] = relationship(
        "Task",
        back_populates="project",
        cascade="all, delete-orphan"
    )
    
    events: Mapped[List["CalendarEvent"]] = relationship(
        "CalendarEvent",
        back_populates="project"
    )
    
    files: Mapped[List["FileItem"]] = relationship(
        "FileItem",
        back_populates="project",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Project(id={self.id}, code={self.code}, name={self.name})>"


class ProjectMember(Base):
    """Project member model - many-to-many relationship between projects and users"""
    __tablename__ = "project_members"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Foreign keys
    project_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Role
    role: Mapped[str] = mapped_column(
        String(50),
        default="member",
        nullable=False
    )
    
    # Timestamp
    joined_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    
    # Constraints
    __table_args__ = (
        CheckConstraint("role IN ('owner', 'admin', 'member', 'viewer')", name="check_member_role"),
    )
    
    # Relationships
    project: Mapped["Project"] = relationship(
        "Project",
        back_populates="members"
    )
    
    user: Mapped["User"] = relationship(
        "User",
        back_populates="project_memberships"
    )
    
    def __repr__(self) -> str:
        return f"<ProjectMember(project_id={self.project_id}, user_id={self.user_id}, role={self.role})>"
