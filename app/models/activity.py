"""
Activity log model - audit trail for all actions
"""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import String, Integer, TIMESTAMP, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, INET
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class ActivityLog(Base):
    """Activity log model - tracks all user actions for audit"""
    __tablename__ = "activity_logs"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Action details
    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )  # created, updated, deleted, etc.
    entity_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )  # task, project, material, etc.
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    
    # User who performed action
    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True
    )
    
    # Changes tracking (store old and new values)
    changes: Mapped[dict | None] = mapped_column(JSONB)
    
    # Additional context
    ip_address: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(String(500))
    
    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True
    )
    
    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="activity_logs"
    )
    
    def __repr__(self) -> str:
        return f"<ActivityLog(id={self.id}, action={self.action}, entity_type={self.entity_type})>"
