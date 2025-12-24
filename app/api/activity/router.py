"""
Activity logs router - audit trail and activity tracking
"""
from typing import List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from pydantic import BaseModel

from app.core import get_db
from app.models import User, ActivityLog, Project
from app.api.deps import get_current_user, get_pagination_params, PaginationParams
from app.schemas import PaginatedResponse


router = APIRouter(prefix="/activity", tags=["Activity"])


# Schemas
class ActivityLogResponse(BaseModel):
    """Activity log response schema"""
    id: int
    user_id: int
    user_name: str
    action: str
    entity_type: str
    entity_id: int
    description: str
    metadata: dict | None
    ip_address: str | None
    user_agent: str | None
    created_at: datetime
    
    model_config = {"from_attributes": True}


class ActivityStats(BaseModel):
    """Activity statistics"""
    total_activities: int
    unique_users: int
    most_common_action: str | None


@router.get("/", response_model=PaginatedResponse[ActivityLogResponse])
async def list_activities(
    pagination: PaginationParams = Depends(get_pagination_params),
    entity_type: str | None = None,
    entity_id: int | None = None,
    user_id: int | None = None,
    action: str | None = None,
    days: int = Query(default=7, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get activity logs"""
    query = select(ActivityLog).options(selectinload(ActivityLog.user))
    
    # Filter by date range
    start_date = datetime.utcnow() - timedelta(days=days)
    query = query.where(
        ActivityLog.created_at >= start_date,
        ActivityLog.user_id == current_user.id
    )
    
    if entity_type:
        query = query.where(ActivityLog.entity_type == entity_type)
    
    if entity_id:
        query = query.where(ActivityLog.entity_id == entity_id)
    
    if user_id:
        query = query.where(ActivityLog.user_id == user_id)
    
    if action:
        query = query.where(ActivityLog.action == action)
    
    query = query.order_by(ActivityLog.created_at.desc())
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    activities = result.scalars().all()
    
    return {
        "data": [
            {
                **activity.__dict__,
                "user_name": activity.user.name if activity.user else "Unknown"
            }
            for activity in activities
        ],
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.get("/project/{project_id}", response_model=PaginatedResponse[ActivityLogResponse])
async def get_project_activities(
    project_id: int,
    pagination: PaginationParams = Depends(get_pagination_params),
    days: int = Query(default=7, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get activities for a specific project"""
    # Verify project exists
    project_result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    if not project_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    query = select(ActivityLog).options(selectinload(ActivityLog.user))
    
    # Filter by date range
    start_date = datetime.utcnow() - timedelta(days=days)
    query = query.where(
        ActivityLog.created_at >= start_date,
        ActivityLog.user_id == current_user.id
    )
    
    # Filter by project or project-related entities
    query = query.where(
        or_(
            (ActivityLog.entity_type == "project") & (ActivityLog.entity_id == project_id),
            (ActivityLog.entity_type == "task"),  # All task activities could be related
        )
    )
    
    query = query.order_by(ActivityLog.created_at.desc())
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    activities = result.scalars().all()
    
    return {
        "data": [
            {
                **activity.__dict__,
                "user_name": activity.user.name if activity.user else "Unknown"
            }
            for activity in activities
        ],
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.get("/stats", response_model=ActivityStats)
async def get_activity_stats(
    days: int = Query(default=7, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get activity statistics"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    result = await db.execute(
        select(
            func.count(ActivityLog.id).label("total"),
            func.count(func.distinct(ActivityLog.user_id)).label("unique_users")
        )
        .where(ActivityLog.created_at >= start_date)
    )
    stats = result.first()
    
    # Get most common action
    action_result = await db.execute(
        select(ActivityLog.action, func.count(ActivityLog.id).label("count"))
        .where(ActivityLog.created_at >= start_date)
        .group_by(ActivityLog.action)
        .order_by(func.count(ActivityLog.id).desc())
        .limit(1)
    )
    most_common = action_result.first()
    
    return {
        "total_activities": stats.total if stats else 0,
        "unique_users": stats.unique_users if stats else 0,
        "most_common_action": most_common.action if most_common else None
    }


@router.get("/me", response_model=PaginatedResponse[ActivityLogResponse])
async def get_my_activities(
    pagination: PaginationParams = Depends(get_pagination_params),
    days: int = Query(default=7, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's activity logs"""
    query = select(ActivityLog).options(selectinload(ActivityLog.user))
    
    # Filter by date range
    start_date = datetime.utcnow() - timedelta(days=days)
    query = query.where(
        ActivityLog.created_at >= start_date,
        ActivityLog.user_id == current_user.id
    )
    
    query = query.order_by(ActivityLog.created_at.desc())
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    activities = result.scalars().all()
    
    return {
        "data": [
            {
                **activity.__dict__,
                "user_name": current_user.name
            }
            for activity in activities
        ],
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }
