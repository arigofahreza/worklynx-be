"""
Notification model - handles user notifications
"""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import String, Integer, Text, TIMESTAMP, Boolean, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.task import Task
    from app.models.project import Project
    from app.models.comment import Comment


class Notification(Base):
    """Notification model"""
    __tablename__ = "notifications"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Content
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Notification type
    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True
    )
    
    # Status
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    
    # Relations
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Related entities (polymorphic-like)
    related_task_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("tasks.id", ondelete="CASCADE")
    )
    related_project_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    related_comment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("comments.id", ondelete="CASCADE")
    )
    
    # Action URL
    action_url: Mapped[str | None] = mapped_column(Text)
    
    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True
    )
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "type IN ('task_assigned', 'task_updated', 'comment_added', 'deadline_reminder', 'project_update', 'mention', 'system')",
            name="check_notification_type"
        ),
    )
    
    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="notifications"
    )
    
    def __repr__(self) -> str:
        return f"<Notification(id={self.id}, user_id={self.user_id}, type={self.type})>"
