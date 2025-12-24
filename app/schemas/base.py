"""
Base schemas for common response patterns
"""
from typing import Generic, TypeVar, List, Optional
from pydantic import BaseModel


DataT = TypeVar('DataT')


class PaginationMeta(BaseModel):
    """Pagination metadata"""
    page: int
    limit: int
    total: int
    total_pages: int


class PaginatedResponse(BaseModel, Generic[DataT]):
    """Generic paginated response"""
    data: List[DataT]
    meta: PaginationMeta


class ErrorResponse(BaseModel):
    """Standard error response"""
    error: bool = True
    message: str
    code: str
    details: Optional[dict] = None


class SuccessResponse(BaseModel):
    """Standard success response"""
    success: bool = True
    message: str
    data: Optional[dict] = None
