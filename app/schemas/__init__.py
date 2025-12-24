"""Schemas package initialization"""
from app.schemas.base import (
    PaginationMeta,
    PaginatedResponse,
    ErrorResponse,
    SuccessResponse
)
from app.schemas.auth import (
    GoogleAuthRequest,
    TokenResponse,
    TokenRefreshRequest,
    LoginRequest,
    RegisterRequest
)
from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserPublic,
    UserList
)
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectDetailResponse,
    ProjectList,
    ProjectMemberAdd,
    ProjectMemberUpdate,
    ProjectMemberResponse,
    ProjectStatus,
    ProjectPriority,
    MemberRole
)
from app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskList,
    TaskDetailResponse,
    KanbanBoard,
    KanbanColumn,
    TaskStatus,
    TaskPriority
)
from app.schemas.calendar import (
    CalendarEventCreate,
    CalendarEventUpdate,
    CalendarEventResponse,
    CalendarEventDetailResponse,
    CalendarEventList,
    EventAttendeeResponse,
    AttendeeResponseUpdate,
    AttendeeStatus,
    EventType
)
from app.schemas.catalog import (
    SupplierCreate,
    SupplierUpdate,
    SupplierResponse,
    SupplierList,
    MaterialCreate,
    MaterialUpdate,
    MaterialResponse,
    MaterialList
)

__all__ = [
    # Base
    "PaginationMeta",
    "PaginatedResponse",
    "ErrorResponse",
    "SuccessResponse",
    # Auth
    "GoogleAuthRequest",
    "TokenResponse",
    "TokenRefreshRequest",
    "LoginRequest",
    "RegisterRequest",
    # User
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "UserPublic",
    "UserList",
    # Project
    "ProjectCreate",
    "ProjectUpdate",
    "ProjectResponse",
    "ProjectDetailResponse",
    "ProjectList",
    "ProjectMemberAdd",
    "ProjectMemberUpdate",
    "ProjectMemberResponse",
    "ProjectStatus",
    "ProjectPriority",
    "MemberRole",
    # Task
    "TaskCreate",
    "TaskUpdate",
    "TaskResponse",
    "TaskList",
    "TaskDetailResponse",
    "KanbanBoard",
    "KanbanColumn",
    "TaskStatus",
    "TaskPriority",
    # Calendar
    "CalendarEventCreate",
    "CalendarEventUpdate",
    "CalendarEventResponse",
    "CalendarEventDetailResponse",
    "CalendarEventList",
    "EventAttendeeResponse",
    "AttendeeResponseUpdate",
    "AttendeeStatus",
    "EventType",
    # Catalog
    "SupplierCreate",
    "SupplierUpdate",
    "SupplierResponse",
    "SupplierList",
    "MaterialCreate",
    "MaterialUpdate",
    "MaterialResponse",
    "MaterialList",
]
