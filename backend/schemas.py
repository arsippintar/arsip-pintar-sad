from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from uuid import UUID
from datetime import datetime

# --- USER SCHEMAS ---

class UserBase(BaseModel):
    email: EmailStr

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserRegister(UserBase):
    password: str = Field(..., min_length=8)

class UserOut(UserBase):
    id: UUID
    email: EmailStr
    penyimpanan_terpakai_byte: int
    kuota_penyimpanan_byte: int
    class Config:
        from_attributes = True # Agar Pydantic bisa membaca model SQLAlchemy

class UserMeResponse(BaseModel):
    id: UUID
    email: EmailStr
    penyimpanan_terpakai_byte: int
    kuota_penyimpanan_byte: int

    class Config:
        from_attributes = True

# --- TOKEN SCHEMAS ---

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    sub: Optional[str] = None


# --- DOCUMENT & CLASSIFICATION SCHEMAS ---

# Untuk alur konfirmasi di C4.2 (Tahap 5: Finalisasi)
class KonfirmasiDokumen(BaseModel):
    id_label_final: int # FK ke tabel labels
    tags: List[str] = [] # Daftar nama tag yang ingin ditempelkan

# Untuk menampilkan data dokumen di Dashboard
class DokumenOut(BaseModel):
    id: UUID
    nama_file_asli: str
    nama_file_sistem: Optional[str] = None   # ← TAMBAH
    status: str
    ukuran_byte: int
    waktu_upload: datetime
    id_label_final: Optional[int]
    hasil_klasifikasi: Optional[str] = None
    confidence: Optional[float] = None
    status_klasifikasi: Optional[str] = None
    
    class Config:
        from_attributes = True

# --- RESET PASSWORD SCHEMAS ---

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)
# schemas.py
class KonfirmasiPayload(BaseModel):
    nama_file_asli: Optional[str] = None
    status_klasifikasi: Optional[str] = None
    tags: List[str] = []
    id_label_final: Optional[int] = None  

# --------------------------------------


# class UserRegister(BaseModel):
#     full_name: str
#     email: EmailStr
#     password: str = Field(..., min_length=8)



# class TokenData(BaseModel):
#     access_token: str
#     token_type: str
#     role: str
#     full_name: str

# class KonfirmasiDokumen(BaseModel):
#     nama_file_asli: str
#     status_klasifikasi: str
#     tags: List[str] = []
