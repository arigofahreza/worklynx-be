"""
Comments router - task comments management
"""
from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from pydantic import BaseModel

from app.core import get_db
from app.models import User, Comment, Task, task
from app.api.deps import get_current_user


router = APIRouter(prefix="/comments", tags=["Comments"])


# Schemas
class CommentCreate(BaseModel):
    """Create comment schema"""
    content: str
    task_id: int
    parent_comment_id: int | None = None


class CommentUpdate(BaseModel):
    """Update comment schema"""
    content: str


class CommentResponse(BaseModel):
    """Comment response schema"""
    id: int
    content: str
    task_id: int
    author_id: int
    author_name: str
    author_avatar: str | None
    parent_comment_id: int | None
    is_edited: bool
    edited_at: datetime | None
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}


@router.get("/task/{task_id}", response_model=List[CommentResponse])
async def list_task_comments(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all comments for a task"""
    # Check task exists
    task_result = await db.execute(
        select(Task).where(Task.id == task_id)
    )
    if not task_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Get comments
    result = await db.execute(
        select(Comment)
        .options(selectinload(Comment.author))
        .where(Comment.task_id == task_id)
        .order_by(Comment.created_at.desc())
    )
    comments = result.scalars().all()
    
    return [
        CommentResponse(
            id=comment.id,
            content=comment.content,
            task_id=task_id,
            author_id=comment.author_id or 0,
            author_name=comment.author.name if comment.author else "Anonymous",
            author_avatar=comment.author.avatar_url if comment.author else None,
            parent_comment_id=comment.parent_comment_id,
            is_edited=comment.is_edited,
            edited_at=comment.edited_at,
            created_at=comment.created_at,
            updated_at=comment.updated_at
        )
        for comment in comments
    ]


@router.post("/", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(
    comment_data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new comment"""
    # Validate task exists
    task_result = await db.execute(
        select(Task).where(Task.id == comment_data.task_id)
    )
    if not task_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Validate parent comment if provided
    if comment_data.parent_comment_id:
        parent_result = await db.execute(
            select(Comment).where(Comment.id == comment_data.parent_comment_id)
        )
        if not parent_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent comment not found"
            )
    
    # Create comment
    comment = Comment(
        content=comment_data.content,
        task_id=comment_data.task_id,
        author_id=1,  # Dev: Set to None
        parent_comment_id=comment_data.parent_comment_id
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    
    # Load author if exists
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Comment)
        .options(selectinload(Comment.author))
        .where(Comment.id == comment.id)
    )
    comment = result.scalar_one()
    
    return CommentResponse(
        id=comment.id,
        content=comment.content,
        task_id=comment_data.task_id,
        author_id=comment.author_id or 0,
        author_name=comment.author.name if comment.author else "Anonymous",
        author_avatar=comment.author.avatar_url if comment.author else None,
        parent_comment_id=comment.parent_comment_id,
        is_edited=comment.is_edited,
        edited_at=comment.edited_at,
        created_at=comment.created_at,
        updated_at=comment.updated_at
    )


@router.put("/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: int,
    comment_data: CommentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a comment"""
    result = await db.execute(
        select(Comment).where(Comment.id == comment_id)
    )
    comment = result.scalar_one_or_none()
    
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found"
        )
    
    # Check ownership
    if comment.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own comments"
        )
    
    # Update comment
    comment.content = comment_data.content
    comment.is_edited = True
    comment.edited_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(comment)
    
    # Load author if exists
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Comment)
        .options(selectinload(Comment.author))
        .where(Comment.id == comment_id)
    )
    comment = result.scalar_one()
    
    return CommentResponse(
        id=comment.id,
        content=comment.content,
        task_id=comment.task_id or 0,
        author_id=comment.author_id or 0,
        author_name=comment.author.name if comment.author else "Anonymous",
        author_avatar=comment.author.avatar_url if comment.author else None,
        parent_comment_id=comment.parent_comment_id,
        is_edited=comment.is_edited,
        edited_at=comment.edited_at,
        created_at=comment.created_at,
        updated_at=comment.updated_at
    )


@router.delete("/{comment_id}")
async def delete_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a comment"""
    result = await db.execute(
        select(Comment).where(Comment.id == comment_id)
    )
    comment = result.scalar_one_or_none()
    
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found"
        )
    
    # Check ownership
    if comment.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own comments"
        )
    
    await db.delete(comment)
    await db.commit()
    
    return {"success": True, "message": "Comment deleted successfully"}
