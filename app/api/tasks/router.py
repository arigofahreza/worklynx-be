"""
Tasks router - task management and kanban board endpoints
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.core import get_db
from app.models import User, Task, Project
from app.schemas import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskList,
    TaskDetailResponse,
    KanbanBoard,
    KanbanColumn,
    TaskStatus,
    TaskPriority,
    PaginatedResponse,
    SuccessResponse
)
from app.api.deps import get_current_user, get_pagination_params, PaginationParams


router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/", response_model=PaginatedResponse[TaskList])
async def list_tasks(
    pagination: PaginationParams = Depends(get_pagination_params),
    project_id: Optional[int] = Query(None, description="Filter by project"),
    status_filter: Optional[TaskStatus] = Query(None, description="Filter by status"),
    priority: Optional[TaskPriority] = Query(None, description="Filter by priority"),
    assigned_to: Optional[int] = Query(None, description="Filter by assignee"),
    search: Optional[str] = Query(None, description="Search in title"),
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """List all tasks with pagination and filters"""
    query = select(Task).options(
        selectinload(Task.assignee),
        selectinload(Task.project)
    )
    
    # Apply filters
    if project_id:
        query = query.where(Task.project_id == project_id)
    
    if status_filter:
        query = query.where(Task.status == status_filter)
    
    if priority:
        query = query.where(Task.priority == priority)
    
    if assigned_to:
        query = query.where(Task.assigned_to == assigned_to)
    
    if search:
        query = query.where(Task.title.ilike(f"%{search}%"))
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    # Format response
    task_list = [
        TaskList(
            id=task.id,
            title=task.title,
            status=TaskStatus(task.status),
            priority=TaskPriority(task.priority),
            progress=task.progress,
            due_date=task.due_date,
            assigned_to=task.assigned_to,
            assignee_name=task.assignee.name if task.assignee else None,
            project_id=task.project_id,
            project_name=task.project.name if task.project else None,
            tags=task.tags,
            created_at=task.created_at
        )
        for task in tasks
    ]
    
    return {
        "data": task_list,
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Create a new task"""
    # Validate project exists if provided
    if task_data.project_id:
        project_result = await db.execute(
            select(Project).where(Project.id == task_data.project_id)
        )
        if not project_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
    
    # Validate assignee exists if provided
    if task_data.assigned_to:
        user_result = await db.execute(
            select(User).where(User.id == task_data.assigned_to)
        )
        if not user_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assignee user not found"
            )
    
    # Create task
    task = Task(
        **task_data.model_dump(),
        created_by=current_user.id
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    
    # Load relationships
    result = await db.execute(
        select(Task)
        .options(selectinload(Task.assignee), selectinload(Task.creator), selectinload(Task.project))
        .where(Task.id == task.id)
    )
    task = result.scalar_one()
    
    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        status=TaskStatus(task.status),
        priority=TaskPriority(task.priority),
        progress=task.progress,
        start_date=task.start_date,
        due_date=task.due_date,
        estimated_hours=task.estimated_hours,
        actual_hours=task.actual_hours,
        project_id=task.project_id,
        assigned_to=task.assigned_to,
        tags=task.tags,
        completed_at=task.completed_at,
        created_by=task.created_by,
        creator_name=task.creator.name if task.creator else None,
        assignee_name=task.assignee.name if task.assignee else None,
        project_name=task.project.name if task.project else None,
        created_at=task.created_at,
        updated_at=task.updated_at
    )


@router.get("/kanban", response_model=KanbanBoard)
async def get_kanban_board(
    project_id: Optional[int] = Query(None, description="Filter by project"),
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Get kanban board view grouped by status"""
    query = select(Task).options(
        selectinload(Task.assignee),
        selectinload(Task.project)
    )
    
    if project_id:
        query = query.where(Task.project_id == project_id)
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    # Group by status
    columns = []
    for status_value in TaskStatus:
        status_tasks = [
            TaskList(
                id=task.id,
                title=task.title,
                status=TaskStatus(task.status),
                priority=TaskPriority(task.priority),
                progress=task.progress,
                due_date=task.due_date,
                assigned_to=task.assigned_to,
                assignee_name=task.assignee.name if task.assignee else None,
                project_id=task.project_id,
                project_name=task.project.name if task.project else None,
                tags=task.tags,
                created_at=task.created_at
            )
            for task in tasks if task.status == status_value
        ]
        columns.append(KanbanColumn(
            status=status_value,
            tasks=status_tasks,
            count=len(status_tasks)
        ))
    
    return {
        "columns": columns,
        "project_id": project_id
    }


@router.get("/{task_id}", response_model=TaskDetailResponse)
async def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Get task details"""
    result = await db.execute(
        select(Task)
        .options(
            selectinload(Task.assignee),
            selectinload(Task.creator),
            selectinload(Task.project),
            selectinload(Task.comments),
            selectinload(Task.files)
        )
        .where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    return TaskDetailResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        status=TaskStatus(task.status),
        priority=TaskPriority(task.priority),
        progress=task.progress,
        start_date=task.start_date,
        due_date=task.due_date,
        estimated_hours=task.estimated_hours,
        actual_hours=task.actual_hours,
        project_id=task.project_id,
        assigned_to=task.assigned_to,
        tags=task.tags,
        completed_at=task.completed_at,
        created_by=task.created_by,
        creator_name=task.creator.name if task.creator else None,
        assignee_name=task.assignee.name if task.assignee else None,
        project_name=task.project.name if task.project else None,
        created_at=task.created_at,
        updated_at=task.updated_at,
        comment_count=len(task.comments),
        file_count=len(task.files)
    )


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Update task"""
    result = await db.execute(
        select(Task).where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Validate assignee if being updated
    update_data = task_data.model_dump(exclude_unset=True)
    if "assigned_to" in update_data and update_data["assigned_to"]:
        user_result = await db.execute(
            select(User).where(User.id == update_data["assigned_to"])
        )
        if not user_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assignee user not found"
            )
    
    # Update fields
    for field, value in update_data.items():
        setattr(task, field, value)
    
    # Mark as completed if status is done
    if task_data.status == TaskStatus.DONE and not task.completed_at:
        from datetime import datetime
        task.completed_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(task)
    # Load relationships
    result = await db.execute(
        select(Task)
        .options(selectinload(Task.assignee), selectinload(Task.creator), selectinload(Task.project))
        .where(Task.id == task_id)
    )
    task = result.scalar_one()
    
    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        status=TaskStatus(task.status),
        priority=TaskPriority(task.priority),
        progress=task.progress,
        start_date=task.start_date,
        due_date=task.due_date,
        estimated_hours=task.estimated_hours,
        actual_hours=task.actual_hours,
        project_id=task.project_id,
        assigned_to=task.assigned_to,
        tags=task.tags,
        completed_at=task.completed_at,
        created_by=task.created_by,
        creator_name=task.creator.name if task.creator else None,
        assignee_name=task.assignee.name if task.assignee else None,
        project_name=task.project.name if task.project else None,
        created_at=task.created_at,
        updated_at=task.updated_at
    )


@router.delete("/{task_id}", response_model=SuccessResponse)
async def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Delete task"""
    result = await db.execute(
        select(Task).where(Task.id == task_id)
    )
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    await db.delete(task)
    await db.commit()
    
    return {
        "success": True,
        "message": "Task deleted successfully"
    }


@router.put("/{task_id}/assign", response_model=TaskResponse)
async def assign_task(
    task_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Assign task to user"""
    # Get task
    task_result = await db.execute(
        select(Task).where(Task.id == task_id)
    )
    task = task_result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Validate user
    user_result = await db.execute(
        select(User).where(User.id == user_id)
    )
    if not user_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    task.assigned_to = user_id
    await db.commit()
    await db.refresh(task)
    # Load relationships
    result = await db.execute(
        select(Task)
        .options(selectinload(Task.assignee), selectinload(Task.creator), selectinload(Task.project))
        .where(Task.id == task_id)
    )
    task = result.scalar_one()
    
    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        status=TaskStatus(task.status),
        priority=TaskPriority(task.priority),
        progress=task.progress,
        start_date=task.start_date,
        due_date=task.due_date,
        estimated_hours=task.estimated_hours,
        actual_hours=task.actual_hours,
        project_id=task.project_id,
        assigned_to=task.assigned_to,
        tags=task.tags,
        completed_at=task.completed_at,
        created_by=task.created_by,
        creator_name=task.creator.name if task.creator else None,
        assignee_name=task.assignee.name if task.assignee else None,
        project_name=task.project.name if task.project else None,
        created_at=task.created_at,
        updated_at=task.updated_at
    )
