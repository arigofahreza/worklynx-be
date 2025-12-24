"""
User model - handles user accounts and authentication
"""
from datetime import datetime
from typing import List, TYPE_CHECKING
from sqlalchemy import String, Boolean, Integer, Text, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.project import Project, ProjectMember
    from app.models.task import Task
    from app.models.calendar import CalendarEvent, EventAttendee
    from app.models.file import FileItem
    from app.models.comment import Comment
    from app.models.notification import Notification
    from app.models.activity import ActivityLog


class User(Base):
    """User model"""
    __tablename__ = "users"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Basic info
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    username: Mapped[str | None] = mapped_column(String(100), unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    
    # OAuth fields
    google_id: Mapped[str | None] = mapped_column(String(255), unique=True, index=True)
    avatar_url: Mapped[str | None] = mapped_column(Text)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Profile fields
    phone: Mapped[str | None] = mapped_column(String(50))
    position: Mapped[str | None] = mapped_column(String(100))
    department: Mapped[str | None] = mapped_column(String(100))
    bio: Mapped[str | None] = mapped_column(Text)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    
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

    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Relationships
    created_projects: Mapped[List["Project"]] = relationship(
        "Project",
        back_populates="creator",
        foreign_keys="Project.created_by"
    )
    
    project_memberships: Mapped[List["ProjectMember"]] = relationship(
        "ProjectMember",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    assigned_tasks: Mapped[List["Task"]] = relationship(
        "Task",
        back_populates="assignee",
        foreign_keys="Task.assigned_to"
    )
    
    created_tasks: Mapped[List["Task"]] = relationship(
        "Task",
        back_populates="creator",
        foreign_keys="Task.created_by"
    )
    
    created_events: Mapped[List["CalendarEvent"]] = relationship(
        "CalendarEvent",
        back_populates="creator"
    )
    
    event_attendances: Mapped[List["EventAttendee"]] = relationship(
        "EventAttendee",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    uploaded_files: Mapped[List["FileItem"]] = relationship(
        "FileItem",
        back_populates="uploader"
    )
    
    comments: Mapped[List["Comment"]] = relationship(
        "Comment",
        back_populates="author"
    )
    
    notifications: Mapped[List["Notification"]] = relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    activity_logs: Mapped[List["ActivityLog"]] = relationship(
        "ActivityLog",
        back_populates="user"
    )
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, name={self.name})>"
