"""
Catalog models - handles suppliers and materials
"""
from datetime import datetime
from typing import List, TYPE_CHECKING
from sqlalchemy import String, Integer, Text, TIMESTAMP, DECIMAL, Boolean, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    pass


class Supplier(Base):
    """Supplier model"""
    __tablename__ = "suppliers"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Document metadata
    document_id: Mapped[str | None] = mapped_column(String(255))
    kode: Mapped[str | None] = mapped_column(String(255))
    kelompok: Mapped[str | None] = mapped_column(String(255))
    
    # Supplier info
    nama_supplier: Mapped[str | None] = mapped_column(Text)
    alamat: Mapped[str | None] = mapped_column(Text)
    nomor_telepon: Mapped[str | None] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(255))
    pic: Mapped[str | None] = mapped_column(String(255))
    hp: Mapped[str | None] = mapped_column(String(255))
    tanggal_update: Mapped[datetime | None] = mapped_column()
    
    # Timestamps
    created_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    updated_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    
    # Foreign keys (admin_users table)
    created_by_id: Mapped[int | None] = mapped_column(Integer, index=True)
    updated_by_id: Mapped[int | None] = mapped_column(Integer, index=True)
    
    # Locale
    locale: Mapped[str | None] = mapped_column(String(255))
    
    def __repr__(self) -> str:
        return f"<Supplier(id={self.id}, kode={self.kode}, nama={self.nama_supplier})>"


class Material(Base):
    """Material model"""
    __tablename__ = "materials"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Document metadata
    document_id: Mapped[str | None] = mapped_column(String(255))
    no: Mapped[int | None] = mapped_column(Integer)
    kode: Mapped[str | None] = mapped_column(String(255))
    kode_ahs: Mapped[str | None] = mapped_column(String(255))
    kelompok: Mapped[str | None] = mapped_column(String(255))
    
    # Material info
    nama: Mapped[str | None] = mapped_column(Text)
    bahan_upah_alat_bantu: Mapped[str | None] = mapped_column(Text)
    satuan: Mapped[str | None] = mapped_column(String(255))
    koefisien: Mapped[float | None] = mapped_column(DECIMAL(10, 2))
    harga_satuan: Mapped[int | None] = mapped_column(Integer)
    jumlah_harga: Mapped[float | None] = mapped_column(DECIMAL(10, 2))
    tanggal_update: Mapped[datetime | None] = mapped_column()
    
    # Timestamps
    created_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    updated_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    
    # Foreign keys (admin_users table)
    created_by_id: Mapped[int | None] = mapped_column(Integer, index=True)
    updated_by_id: Mapped[int | None] = mapped_column(Integer, index=True)
    
    # Locale
    locale: Mapped[str | None] = mapped_column(String(255))
    
    # Relationships - temporarily commented out since no supplier_id FK in materials table
    # supplier: Mapped["Supplier"] = relationship(
    #     "Supplier",
    #     back_populates="materials"
    # )
    
    def __repr__(self) -> str:
        return f"<Material(id={self.id}, kode={self.kode}, nama={self.nama})>"
