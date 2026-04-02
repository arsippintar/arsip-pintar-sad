import uuid
import enum
from datetime import datetime, timezone
from sqlalchemy import (
    String, Integer, BigInteger, DateTime, Float, Text, Boolean, 
    ForeignKey, Numeric, Enum, Table, Column, Index, text
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base

# --- ENUMS ---
class RoleEnum(str, enum.Enum):
    user = 'user'
    superadmin = 'superadmin'

class StatusAkunEnum(str, enum.Enum):
    aktif = 'aktif'
    suspend = 'suspend'
    non_aktif = 'non-aktif'

# --- PIVOT TABLE (Many-to-Many) ---
dokumen_tags = Table(
    "dokumen_tags",
    Base.metadata,
    Column("id_dokumen", String, ForeignKey("dokumen.id", ondelete="CASCADE"), primary_key=True),
    Column("id_tag", Integer, ForeignKey("tags.id_tag", ondelete="CASCADE"), primary_key=True)
)

# --- MODELS ---
class PaketLangganan(Base):
    __tablename__ = "paket_langganan"

    id_paket: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_paket: Mapped[str] = mapped_column(String(50))
    max_kuota_byte: Mapped[int] = mapped_column(BigInteger)
    harga_bulanan: Mapped[float] = mapped_column(Numeric(10, 2))

    # Relasi
    users: Mapped[list["User"]] = relationship("User", back_populates="paket")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    id_paket: Mapped[int] = mapped_column(ForeignKey("paket_langganan.id_paket"), nullable=True)
    
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    kuota_terpakai_byte: Mapped[int] = mapped_column(BigInteger, default=0)
    
    # Langganan & Akses
    langganan_berakhir: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    role: Mapped[RoleEnum] = mapped_column(Enum(RoleEnum), default=RoleEnum.user)
    status_akun: Mapped[StatusAkunEnum] = mapped_column(Enum(StatusAkunEnum), default=StatusAkunEnum.aktif)
    
    # Keamanan (Lupa Password)
    reset_token: Mapped[str] = mapped_column(String, nullable=True)
    reset_token_expires: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Relasi
    paket: Mapped["PaketLangganan"] = relationship("PaketLangganan", back_populates="users")
    dokumen: Mapped[list["Dokumen"]] = relationship("Dokumen", back_populates="uploader")
    tags_dibuat: Mapped[list["Tag"]] = relationship("Tag", back_populates="pembuat")


class KategoriMaster(Base):
    __tablename__ = "kategori_master"

    id_kategori: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_kategori: Mapped[str] = mapped_column(String(100), unique=True)

    # Relasi
    dokumen: Mapped[list["Dokumen"]] = relationship("Dokumen", back_populates="kategori")


class Dokumen(Base):
    __tablename__ = "dokumen"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    uploader_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    id_kategori_svm: Mapped[int] = mapped_column(ForeignKey("kategori_master.id_kategori"), nullable=True)
    
    # Identitas File
    nama_file_asli: Mapped[str] = mapped_column(String, index=True)
    nama_file_sistem: Mapped[str] = mapped_column(String)
    minio_object_name: Mapped[str] = mapped_column(String, unique=True, index=True)
    tipe_file: Mapped[str] = mapped_column(String)
    ukuran_byte: Mapped[int] = mapped_column(Integer)
    waktu_upload: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Soft Delete
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Relasi
    uploader: Mapped["User"] = relationship("User", back_populates="dokumen")
    kategori: Mapped["KategoriMaster"] = relationship("KategoriMaster", back_populates="dokumen")
    metadata_ai: Mapped["MetadataAI"] = relationship("MetadataAI", back_populates="dokumen", uselist=False, cascade="all, delete-orphan")
    tags: Mapped[list["Tag"]] = relationship("Tag", secondary=dokumen_tags, back_populates="dokumen")


class MetadataAI(Base):
    __tablename__ = "metadata_ai"

    # Penambahan Definisi Index GIN PostgreSQL
    __table_args__ = (
        Index("idx_teks_ocr_gin", text("to_tsvector('indonesian', teks_ocr)"), postgresql_using="gin"),
    )

    # ID Dokumen sekaligus menjadi Primary Key (One-to-One)
    id_dokumen: Mapped[str] = mapped_column(ForeignKey("dokumen.id", ondelete="CASCADE"), primary_key=True)
    
    # Hasil AI
    teks_ocr: Mapped[str] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=True)
    status_klasifikasi: Mapped[str] = mapped_column(String(255), default="pending")
    

    # Relasi
    dokumen: Mapped["Dokumen"] = relationship("Dokumen", back_populates="metadata_ai")


class Tag(Base):
    __tablename__ = "tags"

    id_tag: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_tag: Mapped[str] = mapped_column(String(50))
    pembuat_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)

    # Relasi
    pembuat: Mapped["User"] = relationship("User", back_populates="tags_dibuat")
    dokumen: Mapped[list["Dokumen"]] = relationship("Dokumen", secondary=dokumen_tags, back_populates="tags")