"""
File item model - handles file and folder management
"""
from datetime import datetime
from typing import List, TYPE_CHECKING
from sqlalchemy import String, Integer, Text, TIMESTAMP, BigInteger, Boolean, ForeignKey, CheckConstraint, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.project import Project
    from app.models.task import Task


class FileItem(Base):
    """File item model - represents files and folders"""
    __tablename__ = "file_items"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Basic info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    
    # File details
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_url: Mapped[str | None] = mapped_column(Text)
    mime_type: Mapped[str | None] = mapped_column(String(100))
    file_size: Mapped[int | None] = mapped_column(BigInteger)  # Size in bytes
    
    # Folder structure
    parent_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("file_items.id", ondelete="CASCADE"),
        index=True
    )
    
    # Metadata
    description: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[List[str] | None] = mapped_column(ARRAY(Text))
    
    # Relations
    uploaded_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    project_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True
    )
    task_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("tasks.id", ondelete="SET NULL"),
        index=True
    )
    
    # Permissions
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
    
    # Constraints
    __table_args__ = (
        CheckConstraint("type IN ('file', 'folder')", name="check_file_type"),
    )
    
    # Relationships
    uploader: Mapped["User"] = relationship(
        "User",
        back_populates="uploaded_files"
    )
    
    project: Mapped["Project"] = relationship(
        "Project",
        back_populates="files"
    )
    
    task: Mapped["Task"] = relationship(
        "Task",
        back_populates="files"
    )
    
    parent: Mapped["FileItem"] = relationship(
        "FileItem",
        remote_side=[id],
        backref="children"
    )
    
    def __repr__(self) -> str:
        return f"<FileItem(id={self.id}, name={self.name}, type={self.type})>"
