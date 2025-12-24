"""
Comment model - handles threaded comments on tasks
"""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import String, Integer, Text, TIMESTAMP, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.task import Task


class Comment(Base):
    """Comment model - supports nested/threaded comments"""
    __tablename__ = "comments"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Content
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Nested comments support
    parent_comment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("comments.id", ondelete="CASCADE"),
        index=True
    )
    
    # Relations
    task_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("tasks.id", ondelete="CASCADE"),
        index=True
    )
    author_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,  # Allow NULL during development
        index=True
    )
    
    # Edit tracking
    is_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    edited_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    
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
    
    # Relationships
    task: Mapped["Task"] = relationship(
        "Task",
        back_populates="comments"
    )
    
    author: Mapped["User"] = relationship(
        "User",
        back_populates="comments"
    )
    
    parent_comment: Mapped["Comment"] = relationship(
        "Comment",
        remote_side=[id],
        backref="replies"
    )
    
    def __repr__(self) -> str:
        return f"<Comment(id={self.id}, task_id={self.task_id}, author_id={self.author_id})>"
