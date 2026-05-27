import uuid
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import (
    String, Integer, BigInteger, DateTime, Float, Text, Boolean, 
    ForeignKey, Table, Column, Index, func
)
from sqlalchemy.dialects.postgresql import UUID, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base

# --- PIVOT TABLE (Many-to-Many) ---
# Menghubungkan Dokumen dengan Tags sesuai tabel Dokumen_Tags di diagram
dokumen_tags = Table(
    "dokumen_tags",
    Base.metadata,
    Column("id_dokumen", UUID(as_uuid=True), ForeignKey("dokumen.id", ondelete="CASCADE"), primary_key=True),
    Column("id_tag", Integer, ForeignKey("tags.id_tag", ondelete="CASCADE"), primary_key=True)
)

# --- MODELS ---

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    penyimpanan_terpakai_byte: Mapped[int] = mapped_column(BigInteger, default=0)
    kuota_penyimpanan_byte: Mapped[int] = mapped_column(BigInteger)
    refresh_token = mapped_column(String(500), nullable=True)

    # Relasi
    dokumen: Mapped[List["Dokumen"]] = relationship("Dokumen", back_populates="uploader")
    tags: Mapped[List["Tag"]] = relationship("Tag", back_populates="pembuat")
    # ✅ metadata_ai DIHAPUS — tidak ada FK dari metadata_ocr_ai ke users


class Label(Base):
    __tablename__ = "labels"

    id_label: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_label: Mapped[str] = mapped_column(String(100), unique=True)

    # Relasi
    dokumen_final: Mapped[List["Dokumen"]] = relationship("Dokumen", back_populates="label_final")
    prediksi_ai: Mapped[List["MetadataOCRAI"]] = relationship("MetadataOCRAI", back_populates="label_prediksi")


class Dokumen(Base):
    __tablename__ = "dokumen"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_user: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    id_label_final: Mapped[Optional[int]] = mapped_column(ForeignKey("labels.id_label"), nullable=True)
    
    # Identitas & Path
    nama_file_asli: Mapped[str] = mapped_column(String(255))
    nama_file_sistem: Mapped[str] = mapped_column(String(255))
    path_minio: Mapped[str] = mapped_column(String(500))
    tipe_file: Mapped[str] = mapped_column(String(50))
    ukuran_byte: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(50), default="proses")
    
    # Timestamps & Soft Delete
    waktu_upload: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    waktu_hapus: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    #klasifikasi
    
    status_klasifikasi: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        default="pending"
    )

    # Relasi
    uploader: Mapped["User"] = relationship("User", back_populates="dokumen")
    label_final: Mapped["Label"] = relationship("Label", back_populates="dokumen_final")
    metadata_ai: Mapped["MetadataOCRAI"] = relationship(
        "MetadataOCRAI", 
        back_populates="dokumen", 
        uselist=False, 
        cascade="all, delete-orphan"
    )
    tags: Mapped[List["Tag"]] = relationship("Tag", secondary=dokumen_tags, back_populates="dokumen")

class MetadataOCRAI(Base):

    __tablename__ = "metadata_ocr_ai"

    id_dokumen: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dokumen.id"),
        primary_key=True
    )

    id_label_prediksi: Mapped[int | None] = mapped_column(
        ForeignKey("labels.id_label"),
        nullable=True
    )

    teks_ocr_raw: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    teks_tsvector: Mapped[str | None] = mapped_column(TSVECTOR, nullable=True)

    hasil_akurasi: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    is_manually_labeled: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    # RELATIONSHIP
    dokumen: Mapped["Dokumen"] = relationship(
        "Dokumen",
        back_populates="metadata_ai"
    )

    label_prediksi: Mapped["Label"] = relationship(
    "Label",
    back_populates="prediksi_ai"  # ✅ cocok dengan nama di class Label
    )



class Tag(Base):
    __tablename__ = "tags"

    id_tag: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_tag: Mapped[str] = mapped_column(String(100))
    id_user: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)

    # Relasi
    pembuat: Mapped["User"] = relationship("User", back_populates="tags")
    dokumen: Mapped[List["Dokumen"]] = relationship("Dokumen", secondary=dokumen_tags, back_populates="tags")




# class MetadataOCRAI(Base):
#     __tablename__ = "metadata_ocr_ai"

#     # Primary Key sekaligus Foreign Key ke Dokumen (One-to-One)
#     id_dokumen: Mapped[uuid.UUID] = mapped_column(ForeignKey("dokumen.id", ondelete="CASCADE"), primary_key=True)
#     id_label_prediksi: Mapped[Optional[int]] = mapped_column(ForeignKey("labels.id_label"), nullable=True)
    
#     teks_ocr_raw: Mapped[Optional[str]] = mapped_column(Text)
#     # Gunakan TSVECTOR untuk pencarian teks penuh (Full Text Search) PostgreSQL
#     teks_tsvector: Mapped[Optional[any]] = mapped_column(TSVECTOR)
    
#     hasil_akurasi: Mapped[float] = mapped_column(Float, default=0.0)
#     is_manually_labeled: Mapped[bool] = mapped_column(Boolean, default=False)

#     # Index GIN untuk pencarian efisien pada tsvector
#     __table_args__ = (
#         Index("idx_teks_tsvector", "teks_tsvector", postgresql_using="gin"),
#     )

#     # Relasi
#     dokumen: Mapped["Dokumen"] = relationship("Dokumen", back_populates="metadata_ai")
#     label_prediksi: Mapped["Label"] = relationship("Label", back_populates="prediksi_ai")