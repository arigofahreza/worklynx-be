"""
Calendar router - calendar events management endpoints
"""
from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from app.core import get_db
from app.models import User, CalendarEvent, EventAttendee, Task, Project
from app.schemas import (
    CalendarEventCreate,
    CalendarEventUpdate,
    CalendarEventResponse,
    CalendarEventDetailResponse,
    CalendarEventList,
    AttendeeResponseUpdate,
    EventType,
    AttendeeStatus,
    PaginatedResponse,
    SuccessResponse
)
from app.api.deps import get_current_user, get_pagination_params, PaginationParams


router = APIRouter(prefix="/events", tags=["Calendar"])


@router.get("/", response_model=PaginatedResponse[CalendarEventList])
async def list_events(
    pagination: PaginationParams = Depends(get_pagination_params),
    start_date: Optional[datetime] = Query(None, description="Filter events from this date"),
    end_date: Optional[datetime] = Query(None, description="Filter events until this date"),
    event_type: Optional[EventType] = Query(None, description="Filter by event type"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List calendar events with filters"""
    query = select(CalendarEvent)
    
    # Apply filters
    if start_date:
        query = query.where(CalendarEvent.start_datetime >= start_date)
    
    if end_date:
        query = query.where(CalendarEvent.end_datetime <= end_date)
    
    if event_type:
        query = query.where(CalendarEvent.event_type == event_type)
    
    # Order by start time
    query = query.order_by(CalendarEvent.start_datetime)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    events = result.scalars().all()
    
    return {
        "data": events,
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.post("/", response_model=CalendarEventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    event_data: CalendarEventCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new calendar event"""
    # Validate task if provided
    if event_data.task_id:
        task_result = await db.execute(
            select(Task).where(Task.id == event_data.task_id)
        )
        if not task_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
    
    # Validate project if provided
    if event_data.project_id:
        project_result = await db.execute(
            select(Project).where(Project.id == event_data.project_id)
        )
        if not project_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
    
    # Create event
    event_dict = event_data.model_dump(exclude={"attendee_ids"})
    event = CalendarEvent(
        **event_dict,
        created_by=current_user.id
    )
    db.add(event)
    await db.flush()
    
    # Add creator as organizer
    creator_attendee = EventAttendee(
        event_id=event.id,
        user_id=current_user.id,
        is_organizer=True,
        status=AttendeeStatus.ACCEPTED
    )
    db.add(creator_attendee)
    
    # Add other attendees if provided
    if event_data.attendee_ids:
        for user_id in event_data.attendee_ids:
            if user_id != current_user.id:  # Skip creator
                # Validate user exists
                user_result = await db.execute(
                    select(User).where(User.id == user_id)
                )
                if user_result.scalar_one_or_none():
                    attendee = EventAttendee(
                        event_id=event.id,
                        user_id=user_id,
                        status=AttendeeStatus.PENDING
                    )
                    db.add(attendee)
    
    await db.commit()
    await db.refresh(event, ["creator"])
    
    return {
        **event.__dict__,
        "creator_name": event.creator.name if event.creator else None
    }


@router.get("/{event_id}", response_model=CalendarEventDetailResponse)
async def get_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get event details with attendees"""
    result = await db.execute(
        select(CalendarEvent)
        .options(
            selectinload(CalendarEvent.creator),
            selectinload(CalendarEvent.attendees).selectinload(EventAttendee.user)
        )
        .where(CalendarEvent.id == event_id)
    )
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    
    return {
        **event.__dict__,
        "creator_name": event.creator.name if event.creator else None,
        "attendees": [
            {
                "id": a.id,
                "user_id": a.user.id,
                "user_name": a.user.name,
                "user_email": a.user.email,
                "user_avatar": a.user.avatar_url,
                "status": a.status,
                "is_organizer": a.is_organizer,
                "responded_at": a.responded_at
            }
            for a in event.attendees
        ]
    }


@router.put("/{event_id}", response_model=CalendarEventResponse)
async def update_event(
    event_id: int,
    event_data: CalendarEventUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update calendar event"""
    result = await db.execute(
        select(CalendarEvent).where(CalendarEvent.id == event_id)
    )
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    
    # Update fields
    update_data = event_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(event, field, value)
    
    await db.commit()
    await db.refresh(event, ["creator"])
    
    return {
        **event.__dict__,
        "creator_name": event.creator.name if event.creator else None
    }


@router.delete("/{event_id}", response_model=SuccessResponse)
async def delete_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete calendar event"""
    result = await db.execute(
        select(CalendarEvent).where(CalendarEvent.id == event_id)
    )
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    
    await db.delete(event)
    await db.commit()
    
    return {
        "success": True,
        "message": "Event deleted successfully"
    }


@router.post("/{event_id}/attendees", response_model=SuccessResponse, status_code=status.HTTP_201_CREATED)
async def add_attendee(
    event_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add attendee to event"""
    # Check event exists
    event_result = await db.execute(
        select(CalendarEvent).where(CalendarEvent.id == event_id)
    )
    if not event_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    
    # Check user exists
    user_result = await db.execute(
        select(User).where(User.id == user_id)
    )
    if not user_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Check if already attendee
    existing_result = await db.execute(
        select(EventAttendee).where(
            EventAttendee.event_id == event_id,
            EventAttendee.user_id == user_id
        )
    )
    if existing_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already an attendee"
        )
    
    # Add attendee
    attendee = EventAttendee(
        event_id=event_id,
        user_id=user_id,
        status=AttendeeStatus.PENDING
    )
    db.add(attendee)
    await db.commit()
    
    return {
        "success": True,
        "message": "Attendee added successfully"
    }


@router.put("/{event_id}/attendees/{attendee_id}", response_model=SuccessResponse)
async def update_attendee_response(
    event_id: int,
    attendee_id: int,
    response_data: AttendeeResponseUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update attendee RSVP response"""
    result = await db.execute(
        select(EventAttendee).where(
            EventAttendee.id == attendee_id,
            EventAttendee.event_id == event_id
        )
    )
    attendee = result.scalar_one_or_none()
    
    if not attendee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendee not found"
        )
    
    attendee.status = response_data.status
    attendee.responded_at = datetime.utcnow()
    
    await db.commit()
    
    return {
        "success": True,
        "message": "Response updated successfully"
    }


@router.delete("/{event_id}/attendees/{attendee_id}", response_model=SuccessResponse)
async def remove_attendee(
    event_id: int,
    attendee_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Remove attendee from event"""
    result = await db.execute(
        select(EventAttendee).where(
            EventAttendee.id == attendee_id,
            EventAttendee.event_id == event_id
        )
    )
    attendee = result.scalar_one_or_none()
    
    if not attendee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendee not found"
        )
    
    await db.delete(attendee)
    await db.commit()
    
    return {
        "success": True,
        "message": "Attendee removed successfully"
    }


@router.get("/my/upcoming", response_model=List[CalendarEventList])
async def get_my_upcoming_events(
    days: int = Query(7, ge=1, le=90, description="Number of days ahead"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's upcoming events"""
    now = datetime.utcnow()
    future = now + timedelta(days=days)
    
    # Get events where user is attendee
    result = await db.execute(
        select(CalendarEvent)
        .join(EventAttendee)
        .where(
            and_(
                EventAttendee.user_id == current_user.id,
                CalendarEvent.start_datetime >= now,
                CalendarEvent.start_datetime <= future
            )
        )
        .order_by(CalendarEvent.start_datetime)
    )
    events = result.scalars().all()
    
    return events
