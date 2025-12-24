"""
Authentication router - handles login, registration, Google OAuth
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.core import get_db, verify_google_token, generate_token_response, get_password_hash, verify_password
from app.models import User
from app.schemas import (
    GoogleAuthRequest,
    TokenResponse,
    TokenRefreshRequest,
    LoginRequest,
    RegisterRequest,
    UserResponse
)
from app.core.security import decode_token


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/google", response_model=TokenResponse)
async def google_auth(
    auth_data: GoogleAuthRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticate with Google OAuth
    
    1. Verify Google ID token
    2. Create or update user in database
    3. Generate JWT tokens
    """
    # Verify Google token
    google_user = await verify_google_token(auth_data.id_token)
    
    if not google_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token"
        )
    
    # Check if user exists
    result = await db.execute(
        select(User).where(User.google_id == google_user['google_id'])
    )
    user = result.scalar_one_or_none()
    
    if user:
        # Update existing user
        user.name = google_user['name']
        user.avatar_url = google_user['avatar_url']
        user.email_verified = google_user['email_verified']
        user.last_login = datetime.utcnow()
    else:
        # Create new user
        user = User(
            email=google_user['email'],
            name=google_user['name'],
            google_id=google_user['google_id'],
            avatar_url=google_user['avatar_url'],
            email_verified=google_user['email_verified'],
            is_active=True,
            last_login=datetime.utcnow()
        )
        db.add(user)
    
    await db.commit()
    await db.refresh(user)
    
    # Generate tokens
    tokens = generate_token_response(
        user_id=user.id,
        email=user.email,
        name=user.name
    )
    
    return tokens


@router.post("/register", response_model=UserResponse)
async def register(
    user_data: RegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user with email and password
    """
    # Check if email already exists
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if username already exists
    if user_data.username:
        result = await db.execute(
            select(User).where(User.username == user_data.username)
        )
        existing_username = result.scalar_one_or_none()
        
        if existing_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken"
            )
    
    # Create new user
    user = User(
        email=user_data.email,
        name=user_data.name,
        username=user_data.username,
        password_hash=get_password_hash(user_data.password),
        is_active=True,
        email_verified=False
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    return user


@router.post("/login", response_model=TokenResponse)
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Login with email and password
    """
    # Find user by email
    result = await db.execute(
        select(User).where(User.email == login_data.email)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password
    if not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    # Update last login
    user.last_login = datetime.utcnow()
    await db.commit()
    
    # Generate tokens
    tokens = generate_token_response(
        user_id=user.id,
        email=user.email,
        name=user.name
    )
    
    return tokens


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_data: TokenRefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token
    """
    # Decode refresh token
    payload = decode_token(refresh_data.refresh_token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    # Verify token type
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type"
        )
    
    # Get user
    user_id = payload.get("user_id")
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Generate new tokens
    tokens = generate_token_response(
        user_id=user.id,
        email=user.email,
        name=user.name
    )
    
    return tokens


@router.post("/logout")
async def logout():
    """
    Logout user (client should delete tokens)
    """
    return {"message": "Logged out successfully"}
