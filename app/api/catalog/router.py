"""
Catalog router - suppliers and materials management
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.core import get_db
from app.models import User, Supplier, Material
from app.schemas import (
    SupplierCreate,
    SupplierUpdate,
    SupplierResponse,
    SupplierList,
    MaterialCreate,
    MaterialUpdate,
    MaterialResponse,
    MaterialList,
    PaginatedResponse,
    SuccessResponse
)
from app.api.deps import get_current_user, get_pagination_params, PaginationParams


router = APIRouter(prefix="/catalog", tags=["Catalog"])


# ============================================
# SUPPLIERS ENDPOINTS
# ============================================

@router.get("/suppliers", response_model=PaginatedResponse[SupplierList])
async def list_suppliers(
    pagination: PaginationParams = Depends(get_pagination_params),
    kelompok: Optional[str] = Query(None, description="Filter by kelompok"),
    search: Optional[str] = Query(None, description="Search in name, kode, or email"),
    sort_by: Optional[str] = Query(None, description="Sort by field"),
    sort_order: Optional[str] = Query("asc", description="Sort order: asc or desc"),
    pic: Optional[str] = Query(None, description="Filter by PIC"),
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """List all suppliers with pagination and filters"""
    query = select(Supplier)
    
    # Apply filters
    if kelompok:
        query = query.where(Supplier.kelompok == kelompok)
    
    if search:
        query = query.where(
            or_(
                Supplier.nama_supplier.ilike(f"%{search}%"),
                Supplier.kode.ilike(f"%{search}%"),
                Supplier.email.ilike(f"%{search}%")
            )
        )
    
    if pic:
        query = query.where(Supplier.pic.ilike(f"%{pic}%"))

    if sort_by in Supplier.__table__.columns.keys():
        sort_column = getattr(Supplier, sort_by)
        if sort_order and sort_order.lower() == "desc":
            sort_column = sort_column.desc()
        else:
            sort_column = sort_column.asc()
        query = query.order_by(sort_column)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    suppliers = result.scalars().all()
    
    return {
        "data": [SupplierList.model_validate(s) for s in suppliers],
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.post("/suppliers", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
async def create_supplier(
    supplier_data: SupplierCreate,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Create a new supplier"""
    # Create supplier
    supplier = Supplier(**supplier_data.model_dump())
    db.add(supplier)
    await db.commit()
    await db.refresh(supplier)
    
    return SupplierResponse.model_validate(supplier)


@router.get("/suppliers/{supplier_id}", response_model=SupplierResponse)
async def get_supplier(
    supplier_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Get supplier details"""
    result = await db.execute(
        select(Supplier).where(Supplier.id == supplier_id)
    )
    supplier = result.scalar_one_or_none()
    
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found"
        )
    
    return SupplierResponse.model_validate(supplier)


@router.put("/suppliers/{supplier_id}", response_model=SupplierResponse)
async def update_supplier(
    supplier_id: int,
    supplier_data: SupplierUpdate,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Update supplier"""
    result = await db.execute(
        select(Supplier).where(Supplier.id == supplier_id)
    )
    supplier = result.scalar_one_or_none()
    
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found"
        )
    
    # Update fields
    update_data = supplier_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(supplier, field, value)
    
    await db.commit()
    await db.refresh(supplier)
    
    return SupplierResponse.model_validate(supplier)


@router.delete("/suppliers/{supplier_id}", response_model=SuccessResponse)
async def delete_supplier(
    supplier_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Delete supplier"""
    result = await db.execute(
        select(Supplier).where(Supplier.id == supplier_id)
    )
    supplier = result.scalar_one_or_none()
    
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found"
        )
    
    await db.delete(supplier)
    await db.commit()
    
    return {
        "success": True,
        "message": "Supplier deleted successfully"
    }


# ============================================
# MATERIALS ENDPOINTS
# ============================================

@router.get("/materials", response_model=PaginatedResponse[MaterialList])
async def list_materials(
    pagination: PaginationParams = Depends(get_pagination_params),
    kelompok: Optional[str] = Query(None, description="Filter by kelompok"),
    search: Optional[str] = Query(None, description="Search in name, kode, or bahan"),
    sort_by: Optional[str] = Query(None, description="Sort by field"),
    sort_order: Optional[str] = Query("asc", description="Sort order: asc or desc"),
    harga_min: Optional[int] = Query(None, description="Minimum harga"),
    harga_max: Optional[int] = Query(None, description="Maximum harga"),
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """List all materials with pagination and filters"""
    query = select(Material)
    
    # Apply filters
    if kelompok:
        query = query.where(Material.kelompok == kelompok)
    
    if search:
        query = query.where(
            or_(
                Material.nama.ilike(f"%{search}%"),
                Material.kode.ilike(f"%{search}%"),
                Material.bahan_upah_alat_bantu.ilike(f"%{search}%")
            )
        )

    if sort_by in Material.__table__.columns.keys():
        sort_column = getattr(Material, sort_by)
        if sort_order and sort_order.lower() == "desc":
            sort_column = sort_column.desc()
        else:
            sort_column = sort_column.asc()
        query = query.order_by(sort_column)
    
    if harga_min is not None and harga_max is not None:
        query = query.where(
            Material.harga_satuan.between(harga_min, harga_max)
        )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Get paginated results
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    materials = result.scalars().all()
    
    return {
        "data": [MaterialList.model_validate(m) for m in materials],
        "meta": {
            "page": pagination.get_page(),
            "limit": pagination.get_limit(),
            "total": total,
            "total_pages": (total + pagination.get_limit() - 1) // pagination.get_limit()
        }
    }


@router.post("/materials", response_model=MaterialResponse, status_code=status.HTTP_201_CREATED)
async def create_material(
    material_data: MaterialCreate,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Create a new material"""
    # Create material
    material = Material(**material_data.model_dump())
    db.add(material)
    await db.commit()
    await db.refresh(material)
    
    return MaterialResponse.model_validate(material)


@router.get("/materials/{material_id}", response_model=MaterialResponse)
async def get_material(
    material_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Get material details"""
    result = await db.execute(
        select(Material).where(Material.id == material_id)
    )
    material = result.scalar_one_or_none()
    
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material not found"
        )
    
    return MaterialResponse.model_validate(material)


@router.put("/materials/{material_id}", response_model=MaterialResponse)
async def update_material(
    material_id: int,
    material_data: MaterialUpdate,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Update material"""
    result = await db.execute(
        select(Material).where(Material.id == material_id)
    )
    material = result.scalar_one_or_none()
    
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material not found"
        )
    
    # Update fields
    update_data = material_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(material, field, value)
    
    await db.commit()
    await db.refresh(material)
    
    return MaterialResponse.model_validate(material)


@router.delete("/materials/{material_id}", response_model=SuccessResponse)
async def delete_material(
    material_id: int,
    current_user: User = Depends(get_current_user),  # Temporarily disabled for testing
    db: AsyncSession = Depends(get_db)
):
    """Delete material"""
    result = await db.execute(
        select(Material).where(Material.id == material_id)
    )
    material = result.scalar_one_or_none()
    
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material not found"
        )
    
    await db.delete(material)
    await db.commit()
    
    return {
        "success": True,
        "message": "Material deleted successfully"
    }
