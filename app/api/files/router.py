"""
Files router - file upload/download and folder management
"""
from typing import List
from pathlib import Path
import shutil
import mimetypes
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File as FastAPIFile
from fastapi.responses import FileResponse as FastAPIFileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from pydantic import BaseModel

from app.core import get_db, settings
from app.models import User, FileItem, Project
from app.api.deps import get_current_user, get_pagination_params, PaginationParams
from app.schemas import PaginatedResponse


router = APIRouter(prefix="/files", tags=["Files"])


# Schemas
class FolderCreate(BaseModel):
    """Create folder schema"""
    name: str
    project_id: int | None = None
    parent_id: int | None = None


class FileResponse(BaseModel):
    """File response schema"""
    id: int
    name: str
    type: str  # "file" or "folder"
    file_path: str
    file_url: str | None
    file_size: int | None
    mime_type: str | None
    project_id: int | None
    uploaded_by: int
    uploader_name: str
    parent_id: int | None
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}


class FileStats(BaseModel):
    """File statistics"""
    total_files: int
    total_size: int  # in bytes
    folders: int


@router.get("/", response_model=PaginatedResponse[FileResponse])
async def list_files(
    pagination: PaginationParams = Depends(get_pagination_params),
    project_id: int | None = None,
    parent_id: int | None = None,
    file_type: str | None = None,  # "file" or "folder"
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List files and folders"""
    query = select(FileItem).options(selectinload(FileItem.uploader))
    
    if project_id:
        query = query.where(FileItem.project_id == project_id)
    
    if parent_id:
        query = query.where(FileItem.parent_id == parent_id)
    else:
        # Root level - no parent folder
        query = query.where(FileItem.parent_id.is_(None))
    
    if file_type:
        query = query.where(FileItem.type == file_type)
    
    query = query.order_by(
        FileItem.type.desc(),  # folders first
        FileItem.name.asc()
    )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    files = result.scalars().all()
    
    return {
        "data": [
            {
                **file.__dict__,
                "uploader_name": file.uploader.name if file.uploader else "Unknown"
            }
            for file in files
        ],
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.get("/stats", response_model=FileStats)
async def get_file_stats(
    project_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get file statistics"""
    query = select(
        func.count(FileItem.id).label("total_files"),
        func.coalesce(func.sum(FileItem.file_size), 0).label("total_size"),
        func.count(FileItem.id).filter(FileItem.type == "folder").label("folders")
    )
    
    if project_id:
        query = query.where(FileItem.project_id == project_id)
    
    result = await db.execute(query)
    stats = result.first()
    
    return {
        "total_files": stats.total_files if stats else 0,
        "total_size": stats.total_size if stats else 0,
        "folders": stats.folders if stats else 0
    }


@router.post("/folder", response_model=FileResponse, status_code=status.HTTP_201_CREATED)
async def create_folder(
    folder_data: FolderCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new folder"""
    # Validate project if provided
    if folder_data.project_id:
        project_result = await db.execute(
            select(Project).where(Project.id == folder_data.project_id)
        )
        if not project_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
    
    # Validate parent folder if provided
    if folder_data.parent_id:
        parent_result = await db.execute(
            select(FileItem).where(
                FileItem.id == folder_data.parent_id,
                FileItem.type == "folder"
            )
        )
        if not parent_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent folder not found"
            )
    
    # Create folder
    folder = FileItem(
        name=folder_data.name,
        type="folder",
        file_path="",  # Folders don't have file paths
        project_id=folder_data.project_id,
        uploaded_by=current_user.id,
        parent_id=folder_data.parent_id
    )
    db.add(folder)
    await db.commit()
    await db.refresh(folder, ["uploader"])
    
    return {
        **folder.__dict__,
        "uploader_name": folder.uploader.name
    }


@router.post("/upload", response_model=FileResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = FastAPIFile(...),
    project_id: int | None = None,
    parent_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload a file"""
    # Validate project if provided
    if project_id:
        project_result = await db.execute(
            select(Project).where(Project.id == project_id)
        )
        if not project_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
    
    # Validate parent folder if provided
    if parent_id:
        parent_result = await db.execute(
            select(FileItem).where(
                FileItem.id == parent_id,
                FileItem.type == "folder"
            )
        )
        if not parent_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent folder not found"
            )
    
    # Create storage directory if not exists
    storage_path = Path(settings.STORAGE_PATH)
    storage_path.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{timestamp}_{file.filename}"
    file_path = storage_path / safe_filename
    
    # Save file to disk
    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    # Get file size and mime type
    file_size = file_path.stat().st_size
    mime_type, _ = mimetypes.guess_type(file.filename or "")
    
    # Create file record
    file_item = FileItem(
        name=file.filename or "unnamed",
        type="file",
        file_path=str(file_path),
        file_size=file_size,
        mime_type=mime_type or "application/octet-stream",
        project_id=project_id,
        uploaded_by=current_user.id,
        parent_id=parent_id
    )
    db.add(file_item)
    await db.commit()
    await db.refresh(file_item, ["uploader"])
    
    return {
        **file_item.__dict__,
        "uploader_name": file_item.uploader.name
    }


@router.get("/{file_id}")
async def download_file(
    file_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Download a file"""
    result = await db.execute(
        select(FileItem).where(
            FileItem.id == file_id,
            FileItem.type == "file"
        )
    )
    file_item = result.scalar_one_or_none()
    
    if not file_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    if not file_item.file_path or not Path(file_item.file_path).exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on disk"
        )
    
    return FastAPIFileResponse(
        path=file_item.file_path,
        filename=file_item.name,
        media_type=file_item.mime_type or "application/octet-stream"
    )


@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a file or folder"""
    result = await db.execute(
        select(FileItem).where(FileItem.id == file_id)
    )
    file_item = result.scalar_one_or_none()
    
    if not file_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File or folder not found"
        )
    
    # Delete physical file if it's a file (not folder)
    if file_item.type == "file" and file_item.file_path:
        file_path = Path(file_item.file_path)
        if file_path.exists():
            try:
                file_path.unlink()
            except Exception as e:
                # Log error but continue with database deletion
                print(f"Failed to delete file: {str(e)}")
    
    # Delete from database (cascade will handle child items)
    await db.delete(file_item)
    await db.commit()
    
    return {"success": True, "message": f"{file_item.type.capitalize()} deleted successfully"}
