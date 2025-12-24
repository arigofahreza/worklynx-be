"""
Calendar models - handles events and attendees
"""
from datetime import datetime
from typing import List, TYPE_CHECKING
from sqlalchemy import String, Integer, Text, TIMESTAMP, Boolean, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.project import Project
    from app.models.task import Task


class CalendarEvent(Base):
    """Calendar event model"""
    __tablename__ = "calendar_events"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Basic info
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Date & Time
    start_datetime: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        index=True
    )
    end_datetime: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        index=True
    )
    is_all_day: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Location
    location: Mapped[str | None] = mapped_column(String(255))
    
    # Event type
    event_type: Mapped[str] = mapped_column(
        String(50),
        default="meeting",
        nullable=False
    )
    
    # Google Calendar Integration
    google_event_id: Mapped[str | None] = mapped_column(String(255), unique=True, index=True)
    google_calendar_id: Mapped[str | None] = mapped_column(String(255))
    is_synced: Mapped[bool] = mapped_column(Boolean, default=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    
    # Recurrence
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    recurrence_rule: Mapped[str | None] = mapped_column(Text)  # RRULE format
    
    # Relations
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    task_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("tasks.id", ondelete="SET NULL"),
        index=True
    )
    project_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="SET NULL")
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
        CheckConstraint(
            "event_type IN ('meeting', 'deadline', 'reminder', 'personal', 'other')",
            name="check_event_type"
        ),
    )
    
    # Relationships
    creator: Mapped["User"] = relationship(
        "User",
        back_populates="created_events"
    )
    
    task: Mapped["Task"] = relationship(
        "Task",
        back_populates="events"
    )
    
    project: Mapped["Project"] = relationship(
        "Project",
        back_populates="events"
    )
    
    attendees: Mapped[List["EventAttendee"]] = relationship(
        "EventAttendee",
        back_populates="event",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<CalendarEvent(id={self.id}, title={self.title})>"


class EventAttendee(Base):
    """Event attendee model - many-to-many relationship between events and users"""
    __tablename__ = "event_attendees"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Foreign keys
    event_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("calendar_events.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Status
    status: Mapped[str] = mapped_column(
        String(50),
        default="pending",
        nullable=False
    )
    is_organizer: Mapped[bool] = mapped_column(Boolean, default=False)
    responded_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'accepted', 'declined', 'tentative')",
            name="check_attendee_status"
        ),
    )
    
    # Relationships
    event: Mapped["CalendarEvent"] = relationship(
        "CalendarEvent",
        back_populates="attendees"
    )
    
    user: Mapped["User"] = relationship(
        "User",
        back_populates="event_attendances"
    )
    
    def __repr__(self) -> str:
        return f"<EventAttendee(event_id={self.event_id}, user_id={self.user_id}, status={self.status})>"
