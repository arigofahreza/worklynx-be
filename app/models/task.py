"""
Task model - handles tasks and assignments
"""
from datetime import datetime, date
from typing import List, TYPE_CHECKING
from sqlalchemy import String, Integer, Text, TIMESTAMP, Date, DECIMAL, ForeignKey, CheckConstraint, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.project import Project
    from app.models.calendar import CalendarEvent
    from app.models.file import FileItem
    from app.models.comment import Comment


class Task(Base):
    """Task model"""
    __tablename__ = "tasks"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Basic info
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Status
    status: Mapped[str] = mapped_column(
        String(50),
        default="todo",
        nullable=False,
        index=True
    )
    priority: Mapped[str] = mapped_column(
        String(50),
        default="medium",
        nullable=False,
        index=True
    )
    
    # Progress
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Dates
    start_date: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    
    # Estimation
    estimated_hours: Mapped[float | None] = mapped_column(DECIMAL(8, 2))
    actual_hours: Mapped[float] = mapped_column(DECIMAL(8, 2), default=0)
    
    # Relations
    project_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True
    )
    assigned_to: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Tags
    tags: Mapped[List[str] | None] = mapped_column(ARRAY(Text))
    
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
        CheckConstraint("status IN ('todo', 'in-progress', 'review', 'done', 'blocked')", name="check_task_status"),
        CheckConstraint("priority IN ('low', 'medium', 'high', 'urgent')", name="check_task_priority"),
        CheckConstraint("progress >= 0 AND progress <= 100", name="check_task_progress"),
    )
    
    # Relationships
    project: Mapped["Project"] = relationship(
        "Project",
        back_populates="tasks"
    )
    
    assignee: Mapped["User"] = relationship(
        "User",
        back_populates="assigned_tasks",
        foreign_keys=[assigned_to]
    )
    
    creator: Mapped["User"] = relationship(
        "User",
        back_populates="created_tasks",
        foreign_keys=[created_by]
    )
    
    events: Mapped[List["CalendarEvent"]] = relationship(
        "CalendarEvent",
        back_populates="task"
    )
    
    files: Mapped[List["FileItem"]] = relationship(
        "FileItem",
        back_populates="task"
    )
    
    comments: Mapped[List["Comment"]] = relationship(
        "Comment",
        back_populates="task",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Task(id={self.id}, title={self.title}, status={self.status})>"
