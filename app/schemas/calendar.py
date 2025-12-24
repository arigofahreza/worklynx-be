"""
Calendar schemas
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class EventType(str, Enum):
    """Event type enum"""
    MEETING = "meeting"
    DEADLINE = "deadline"
    REMINDER = "reminder"
    PERSONAL = "personal"
    OTHER = "other"


class AttendeeStatus(str, Enum):
    """Attendee status enum"""
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    TENTATIVE = "tentative"


# Base schemas
class CalendarEventBase(BaseModel):
    """Base calendar event schema"""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    start_datetime: datetime
    end_datetime: datetime
    is_all_day: bool = False
    location: Optional[str] = Field(None, max_length=255)
    event_type: EventType = EventType.MEETING
    is_recurring: bool = False
    recurrence_rule: Optional[str] = None
    task_id: Optional[int] = None
    project_id: Optional[int] = None


class CalendarEventCreate(CalendarEventBase):
    """Schema for creating calendar event"""
    attendee_ids: Optional[List[int]] = None


class CalendarEventUpdate(BaseModel):
    """Schema for updating calendar event"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    start_datetime: Optional[datetime] = None
    end_datetime: Optional[datetime] = None
    is_all_day: Optional[bool] = None
    location: Optional[str] = Field(None, max_length=255)
    event_type: Optional[EventType] = None
    is_recurring: Optional[bool] = None
    recurrence_rule: Optional[str] = None


# Response schemas
class EventAttendeeResponse(BaseModel):
    """Event attendee response"""
    id: int
    user_id: int
    user_name: str
    user_email: str
    user_avatar: Optional[str] = None
    status: AttendeeStatus
    is_organizer: bool
    responded_at: Optional[datetime] = None
    
    model_config = {"from_attributes": True}


class CalendarEventResponse(CalendarEventBase):
    """Calendar event response"""
    id: int
    google_event_id: Optional[str] = None
    is_synced: bool
    last_synced_at: Optional[datetime] = None
    created_by: int
    creator_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}


class CalendarEventDetailResponse(CalendarEventResponse):
    """Calendar event detail with attendees"""
    attendees: List[EventAttendeeResponse] = []
    
    model_config = {"from_attributes": True}


class CalendarEventList(BaseModel):
    """Calendar event list item"""
    id: int
    title: str
    start_datetime: datetime
    end_datetime: datetime
    is_all_day: bool
    event_type: EventType
    location: Optional[str] = None
    is_synced: bool
    created_by: int
    
    model_config = {"from_attributes": True}


# Attendee operations
class AttendeeResponseUpdate(BaseModel):
    """Update attendee response"""
    status: AttendeeStatus


# Google Calendar sync
class GoogleCalendarSyncRequest(BaseModel):
    """Request to sync with Google Calendar"""
    calendar_id: str
    sync_past_days: int = Field(default=30, ge=1, le=365)
