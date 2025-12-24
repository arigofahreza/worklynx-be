"""
Notifications router - user notifications management
"""
from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel

from app.core import get_db
from app.models import User, Notification
from app.api.deps import get_current_user, get_pagination_params, PaginationParams
from app.schemas import PaginatedResponse


router = APIRouter(prefix="/notifications", tags=["Notifications"])


# Schemas
class NotificationResponse(BaseModel):
    """Notification response schema"""
    id: int
    title: str
    message: str
    type: str
    is_read: bool
    read_at: datetime | None
    action_url: str | None
    created_at: datetime
    
    model_config = {"from_attributes": True}


class NotificationStats(BaseModel):
    """Notification statistics"""
    total: int
    unread: int
    read: int


@router.get("/", response_model=PaginatedResponse[NotificationResponse])
async def list_notifications(
    pagination: PaginationParams = Depends(get_pagination_params),
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user notifications"""
    # Dev: Show all notifications (no user filter during development)
    query = select(Notification).where(Notification.user_id == current_user.id)
    if unread_only:
        query = query.where(Notification.is_read == False)
    
    query = query.order_by(Notification.created_at.desc())
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    notifications = result.scalars().all()
    
    return {
        "data": notifications,
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.get("/stats", response_model=NotificationStats)
async def get_notification_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get notification statistics"""
    result = await db.execute(
        select(
            func.count(Notification.id).label("total"),
            func.count(Notification.id).filter(Notification.is_read == False).label("unread"),
            func.count(Notification.id).filter(Notification.is_read == True).label("read")
        )
    )
    stats = result.first()
    
    return {
        "total": stats.total if stats else 0,
        "unread": stats.unread if stats else 0,
        "read": stats.read if stats else 0
    }


@router.put("/{notification_id}/read", response_model=NotificationResponse)
async def mark_as_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark notification as read"""
    result = await db.execute(
        select(Notification).where(Notification.id == notification_id)
    )
    notification = result.scalar_one_or_none()
    
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.utcnow()
        await db.commit()
        await db.refresh(notification)
    
    return notification


@router.put("/read-all")
async def mark_all_as_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark all notifications as read"""
    result = await db.execute(
        select(Notification).where(
            Notification.user_id == current_user.id,
            Notification.is_read == False
        )
    )
    notifications = result.scalars().all()
    
    now = datetime.utcnow()
    for notification in notifications:
        notification.is_read = True
        notification.read_at = now
    
    await db.commit()
    
    return {
        "success": True,
        "message": f"Marked {len(notifications)} notifications as read"
    }


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a notification"""
    result = await db.execute(
        select(Notification).where(Notification.id == notification_id)
    )
    notification = result.scalar_one_or_none()
    
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    await db.delete(notification)
    await db.commit()
    
    return {"success": True, "message": "Notification deleted successfully"}


@router.delete("/clear-all")
async def clear_all_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete all user notifications"""
    result = await db.execute(
        select(Notification).where(Notification.user_id == current_user.id)
    )
    notifications = result.scalars().all()
    
    for notification in notifications:
        await db.delete(notification)
    
    await db.commit()
    
    return {
        "success": True,
        "message": f"Deleted {len(notifications)} notifications"
    }
