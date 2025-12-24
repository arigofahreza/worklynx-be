"""
User schemas for request/response validation
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


# Base schema
class UserBase(BaseModel):
    """Base user schema with common fields"""
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=255)
    username: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)
    position: Optional[str] = Field(None, max_length=100)
    department: Optional[str] = Field(None, max_length=100)
    bio: Optional[str] = None


# Request schemas
class UserCreate(UserBase):
    """Schema for creating a new user"""
    password: Optional[str] = Field(None, min_length=8)


class UserUpdate(BaseModel):
    """Schema for updating user"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    username: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=50)
    position: Optional[str] = Field(None, max_length=100)
    department: Optional[str] = Field(None, max_length=100)
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    onboarding_completed: Optional[bool] = False


class UserPasswordUpdate(BaseModel):
    """Schema for password change"""
    old_password: str
    new_password: str = Field(..., min_length=8)


# Response schemas
class UserResponse(UserBase):
    """Schema for user response"""
    id: int
    google_id: Optional[str] = None
    avatar_url: Optional[str] = None
    email_verified: bool
    is_active: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    onboarding_completed: bool
    
    model_config = {"from_attributes": True}


class UserPublic(BaseModel):
    """Public user info (minimal data)"""
    id: int
    name: str
    email: EmailStr
    avatar_url: Optional[str] = None
    position: Optional[str] = None
    
    model_config = {"from_attributes": True}


class UserList(BaseModel):
    """User list item"""
    id: int
    name: str
    email: EmailStr
    avatar_url: Optional[str] = None
    position: Optional[str] = None
    department: Optional[str] = None
    is_active: bool
    
    model_config = {"from_attributes": True}
