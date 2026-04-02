from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, DateTime, Float, Text, Boolean, ForeignKey
from datetime import datetime, timezone, timedelta
from database import Base
import uuid

# 1. BUAT ZONA WAKTU UTC+7 (WIB)
WIB = timezone(timedelta(hours=7))

# Fungsi bantuan untuk mendapatkan waktu saat ini di zona WIB
def get_waktu_sekarang():
    return datetime.now(WIB)

# ==========================================
class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    role: Mapped[str] = mapped_column(String(20), default="user")
    waktu_dibuat: Mapped[datetime] = mapped_column(DateTime, default=get_waktu_sekarang)
    dokumen: Mapped[list["Dokumen"]] = relationship("Dokumen", back_populates="uploader")
    can_create: Mapped[bool] = mapped_column(Boolean, default=True)
    can_read: Mapped[bool] = mapped_column(Boolean, default=True)
    can_update: Mapped[bool] = mapped_column(Boolean, default=True)
    can_delete: Mapped[bool] = mapped_column(Boolean, default=False)


class Dokumen(Base):
    __tablename__ = "dokumen"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    nama_file_asli: Mapped[str] = mapped_column(String, index=True)
    minio_object_name: Mapped[str] = mapped_column(String, unique=True, index=True)
    tipe_file: Mapped[str] = mapped_column(String) 
    ukuran_byte: Mapped[int] = mapped_column()
    kategori_prediksi: Mapped[str] = mapped_column(String, nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=True)
    teks_ocr: Mapped[str] = mapped_column(Text, nullable=True) 
    status_klasifikasi: Mapped[str] = mapped_column(String, default="pending") 
    
    # 3. UBAH DEFAULT WAKTU UPLOAD
    waktu_upload: Mapped[datetime] = mapped_column(DateTime, default=get_waktu_sekarang)

    uploader_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=True)
    uploader: Mapped["User"] = relationship("User", back_populates="dokumen")