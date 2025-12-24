"""
Users router - user management endpoints
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core import get_db
from app.models import User
from app.schemas import UserResponse, UserUpdate, UserList, PaginatedResponse, PaginationMeta, UserCreate
from app.api.deps import get_current_user, get_pagination_params, PaginationParams


router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    """Get current user profile"""
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update current user profile"""
    # Update fields
    update_data = user_data.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(current_user, field, value)
    
    await db.commit()
    await db.refresh(current_user)
    
    return current_user


@router.get("/", response_model=PaginatedResponse[UserList])
async def list_users(
    pagination: PaginationParams = Depends(get_pagination_params),
    email: Optional[str] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """List all users (paginated) - Public endpoint for OAuth, supports email filter"""
    query = select(User)
    
    # Filter by email (for OAuth user lookup)
    if email:
        query = query.where(User.email == email)
    
    # Search by name or email
    if search:
        search_term = f"%{search}%"
        query = query.where(
            (User.name.ilike(search_term)) | (User.email.ilike(search_term))
        )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated users
    result = await db.execute(
        query
        .offset(pagination.get_offset())
        .limit(pagination.get_limit())
    )
    users = result.scalars().all()
    
    return {
        "data": users,
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user by ID"""
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user_oauth(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new user (for OAuth flow) - Public endpoint"""
    # Check if user already exists
    existing_user_result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = existing_user_result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    # Create new user (OAuth users don't need password)
    new_user = User(
        email=user_data.email,
        name=user_data.name,
        password_hash="",  # OAuth users don't have password
        role="user"
    )
    
    # Set optional fields
    if user_data.phone:
        new_user.phone = user_data.phone
    if user_data.username:
        new_user.username = user_data.username
    if user_data.position:
        new_user.position = user_data.position
    if user_data.department:
        new_user.department = user_data.department
    if user_data.bio:
        new_user.bio = user_data.bio
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    return new_user
