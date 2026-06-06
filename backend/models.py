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
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    penyimpanan_terpakai_byte: Mapped[int] = mapped_column(BigInteger, default=0)
    kuota_penyimpanan_byte: Mapped[int] = mapped_column(BigInteger)
    refresh_token = mapped_column(String(500), nullable=True)

    dokumen: Mapped[List["Dokumen"]] = relationship("Dokumen", back_populates="uploader")
    tags: Mapped[List["Tag"]] = relationship("Tag", back_populates="pembuat")


class Label(Base):
    __tablename__ = "labels"

    id_label: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_label: Mapped[str] = mapped_column(String(100), unique=True)

    dokumen_final: Mapped[List["Dokumen"]] = relationship("Dokumen", back_populates="label_final")
    prediksi_ai: Mapped[List["MetadataOCRAI"]] = relationship("MetadataOCRAI", back_populates="label_prediksi")


class Dokumen(Base):
    __tablename__ = "dokumen"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_user: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    id_label_final: Mapped[Optional[int]] = mapped_column(ForeignKey("labels.id_label"), nullable=True)

    nama_file_asli: Mapped[str] = mapped_column(String(255))
    nama_file_sistem: Mapped[str] = mapped_column(String(255))
    path_minio: Mapped[str] = mapped_column(String(500))
    tipe_file: Mapped[str] = mapped_column(String(50))
    ukuran_byte: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(50), default="proses")
    
    waktu_upload: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    waktu_hapus: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


    status_klasifikasi: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        default="pending"
    )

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

    dokumen: Mapped["Dokumen"] = relationship(
        "Dokumen",
        back_populates="metadata_ai"
    )

    label_prediksi: Mapped["Label"] = relationship(
    "Label",
    back_populates="prediksi_ai"
    )



class Tag(Base):
    __tablename__ = "tags"

    id_tag: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nama_tag: Mapped[str] = mapped_column(String(100))
    id_user: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)

    pembuat: Mapped["User"] = relationship("User", back_populates="tags")
    dokumen: Mapped[List["Dokumen"]] = relationship("Dokumen", secondary=dokumen_tags, back_populates="tags")