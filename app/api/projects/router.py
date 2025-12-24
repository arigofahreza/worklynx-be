"""
Projects router - project management endpoints
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.core import get_db
from app.models import User, Project, ProjectMember, Task
from app.schemas import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectDetailResponse,
    ProjectList,
    ProjectMemberAdd,
    ProjectMemberUpdate,
    ProjectMemberResponse,
    PaginatedResponse,
    PaginationMeta,
    SuccessResponse,
    ProjectStatus
)
from app.api.deps import get_current_user, get_pagination_params, PaginationParams


router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("/", response_model=PaginatedResponse[ProjectList])
async def list_projects(
    pagination: PaginationParams = Depends(get_pagination_params),
    status_filter: Optional[ProjectStatus] = Query(None, description="Filter by status"),
    search: Optional[str] = Query(None, description="Search in name or code"),
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """List all projects with pagination and filters"""
    query = select(Project)
    
    # Apply filters
    if status_filter:
        query = query.where(Project.status == status_filter)
    
    if search:
        query = query.where(
            or_(
                Project.name.ilike(f"%{search}%"),
                Project.code.ilike(f"%{search}%")
            )
        )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    projects = result.scalars().all()
    
    return {
        "data": projects,
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Create a new project"""
    # Check if code already exists
    result = await db.execute(
        select(Project).where(Project.code == project_data.code)
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Project with code '{project_data.code}' already exists"
        )
    
    # Create project
    project = Project(
        **project_data.model_dump(),
        created_by=current_user.id
    )
    db.add(project)
    await db.flush()
    
    # Add creator as owner (skip for now during testing)
    # member = ProjectMember(
    #     project_id=project.id,
    #     user_id=1,
    #     role="owner"
    # )
    # db.add(member)
    
    await db.commit()
    await db.refresh(project)
    
    return project


@router.get("/{project_id}", response_model=ProjectDetailResponse)
async def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Get project details with members"""
    result = await db.execute(
        select(Project)
        .options(
            selectinload(Project.members).selectinload(ProjectMember.user),
            selectinload(Project.creator)
        )
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Get task statistics
    task_stats = await db.execute(
        select(
            func.count(Task.id).label("total"),
            func.count(Task.id).filter(Task.status == "done").label("completed")
        )
        .where(Task.project_id == project_id)
    )
    stats = task_stats.first()
    
    # Build response
    response = {
        **project.__dict__,
        "creator_name": project.creator.name if project.creator else None,
        "members": [
            {
                "id": m.id,
                "user_id": m.user.id,
                "user_name": m.user.name,
                "user_email": m.user.email,
                "user_avatar": m.user.avatar_url,
                "role": m.role,
                "joined_at": m.joined_at
            }
            for m in project.members
        ],
        "task_count": stats.total if stats else 0,
        "completed_tasks": stats.completed if stats else 0
    }
    
    return response


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Update project"""
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Update fields
    update_data = project_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)
    
    await db.commit()
    await db.refresh(project)
    
    return project


@router.delete("/{project_id}", response_model=SuccessResponse)
async def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Delete project"""
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    await db.delete(project)
    await db.commit()
    
    return {
        "success": True,
        "message": "Project deleted successfully"
    }


@router.get("/{project_id}/members", response_model=List[ProjectMemberResponse])
async def list_project_members(
    project_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """List project members"""
    result = await db.execute(
        select(ProjectMember)
        .options(selectinload(ProjectMember.user))
        .where(ProjectMember.project_id == project_id)
    )
    members = result.scalars().all()
    
    return [
        {
            "id": m.id,
            "user_id": m.user.id,
            "user_name": m.user.name,
            "user_email": m.user.email,
            "user_avatar": m.user.avatar_url,
            "role": m.role,
            "joined_at": m.joined_at
        }
        for m in members
    ]


@router.post("/{project_id}/members", response_model=ProjectMemberResponse, status_code=status.HTTP_201_CREATED)
async def add_project_member(
    project_id: int,
    member_data: ProjectMemberAdd,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Add member to project"""
    # Check if project exists
    project_result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    if not project_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check if user exists
    user_result = await db.execute(
        select(User).where(User.id == member_data.user_id)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Check if already member
    existing_result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == member_data.user_id
        )
    )
    if existing_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already a member"
        )
    
    # Add member
    member = ProjectMember(
        project_id=project_id,
        user_id=member_data.user_id,
        role=member_data.role
    )
    db.add(member)
    await db.commit()
    await db.refresh(member)
    
    return {
        "id": member.id,
        "user_id": user.id,
        "user_name": user.name,
        "user_email": user.email,
        "user_avatar": user.avatar_url,
        "role": member.role,
        "joined_at": member.joined_at
    }


@router.put("/{project_id}/members/{member_id}", response_model=ProjectMemberResponse)
async def update_project_member(
    project_id: int,
    member_id: int,
    member_data: ProjectMemberUpdate,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Update project member role"""
    result = await db.execute(
        select(ProjectMember)
        .options(selectinload(ProjectMember.user))
        .where(
            ProjectMember.id == member_id,
            ProjectMember.project_id == project_id
        )
    )
    member = result.scalar_one_or_none()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )
    
    member.role = member_data.role
    await db.commit()
    await db.refresh(member)
    
    return {
        "id": member.id,
        "user_id": member.user.id,
        "user_name": member.user.name,
        "user_email": member.user.email,
        "user_avatar": member.user.avatar_url,
        "role": member.role,
        "joined_at": member.joined_at
    }


@router.delete("/{project_id}/members/{member_id}", response_model=SuccessResponse)
async def remove_project_member(
    project_id: int,
    member_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Remove member from project"""
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.id == member_id,
            ProjectMember.project_id == project_id
        )
    )
    member = result.scalar_one_or_none()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )
    
    await db.delete(member)
    await db.commit()
    
    return {
        "success": True,
        "message": "Member removed successfully"
    }
