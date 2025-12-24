"""
Catalog schemas (Suppliers and Materials)
"""
from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


# Supplier schemas
class SupplierBase(BaseModel):
    """Base supplier schema"""
    document_id: Optional[str] = Field(None, max_length=255)
    kode: Optional[str] = Field(None, max_length=255)
    kelompok: Optional[str] = Field(None, max_length=255)
    nama_supplier: Optional[str] = None
    alamat: Optional[str] = None
    nomor_telepon: Optional[str] = Field(None, max_length=255)
    email: Optional[str] = Field(None, max_length=255)
    pic: Optional[str] = Field(None, max_length=255)
    hp: Optional[str] = Field(None, max_length=255)
    tanggal_update: Optional[date] = None
    locale: Optional[str] = Field(None, max_length=255)


class SupplierCreate(SupplierBase):
    """Schema for creating supplier"""
    pass


class SupplierUpdate(BaseModel):
    """Schema for updating supplier"""
    document_id: Optional[str] = Field(None, max_length=255)
    kode: Optional[str] = Field(None, max_length=255)
    kelompok: Optional[str] = Field(None, max_length=255)
    nama_supplier: Optional[str] = None
    alamat: Optional[str] = None
    nomor_telepon: Optional[str] = Field(None, max_length=255)
    email: Optional[str] = Field(None, max_length=255)
    pic: Optional[str] = Field(None, max_length=255)
    hp: Optional[str] = Field(None, max_length=255)
    tanggal_update: Optional[date] = None
    locale: Optional[str] = Field(None, max_length=255)


class SupplierResponse(SupplierBase):
    """Supplier response"""
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    created_by_id: Optional[int] = None
    updated_by_id: Optional[int] = None
    
    model_config = {"from_attributes": True}


class SupplierList(BaseModel):
    """Supplier list item"""
    id: int
    kode: Optional[str] = None
    kelompok: Optional[str] = None
    nama_supplier: Optional[str] = None
    alamat: Optional[str] = None
    nomor_telepon: Optional[str] = None
    email: Optional[str] = None
    pic: Optional[str] = None
    hp: Optional[str] = None
    tanggal_update: Optional[date] = None
    created_at: Optional[datetime] = None
    
    model_config = {"from_attributes": True}


# Material schemas
class MaterialBase(BaseModel):
    """Base material schema"""
    document_id: Optional[str] = Field(None, max_length=255)
    no: Optional[int] = None
    kode: Optional[str] = Field(None, max_length=255)
    kode_ahs: Optional[str] = Field(None, max_length=255)
    kelompok: Optional[str] = Field(None, max_length=255)
    nama: Optional[str] = None
    bahan_upah_alat_bantu: Optional[str] = None
    satuan: Optional[str] = Field(None, max_length=255)
    koefisien: Optional[float] = None
    harga_satuan: Optional[int] = None
    jumlah_harga: Optional[float] = None
    tanggal_update: Optional[date] = None
    locale: Optional[str] = Field(None, max_length=255)


class MaterialCreate(MaterialBase):
    """Schema for creating material"""
    pass


class MaterialUpdate(BaseModel):
    """Schema for updating material"""
    document_id: Optional[str] = Field(None, max_length=255)
    no: Optional[int] = None
    kode: Optional[str] = Field(None, max_length=255)
    kode_ahs: Optional[str] = Field(None, max_length=255)
    kelompok: Optional[str] = Field(None, max_length=255)
    nama: Optional[str] = None
    bahan_upah_alat_bantu: Optional[str] = None
    satuan: Optional[str] = Field(None, max_length=255)
    koefisien: Optional[float] = None
    harga_satuan: Optional[int] = None
    jumlah_harga: Optional[float] = None
    tanggal_update: Optional[date] = None
    locale: Optional[str] = Field(None, max_length=255)


class MaterialResponse(MaterialBase):
    """Material response"""
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    created_by_id: Optional[int] = None
    updated_by_id: Optional[int] = None
    
    model_config = {"from_attributes": True}


class MaterialList(BaseModel):
    """Material list item"""
    id: int
    no: Optional[int] = None
    kode: Optional[str] = None
    kode_ahs: Optional[str] = None
    kelompok: Optional[str] = None
    nama: Optional[str] = None
    bahan_upah_alat_bantu: Optional[str] = None
    satuan: Optional[str] = None
    koefisien: Optional[float] = None
    harga_satuan: Optional[int] = None
    jumlah_harga: Optional[float] = None
    tanggal_update: Optional[date] = None
    created_at: Optional[datetime] = None
    
    model_config = {"from_attributes": True}
