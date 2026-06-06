from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from uuid import UUID
from datetime import datetime

class UserBase(BaseModel):
    email: EmailStr

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserRegister(UserBase):
    full_name: Optional[str] = None 
    password: str = Field(..., min_length=8)

class UserOut(UserBase):
    id: UUID
    email: EmailStr
    full_name: Optional[str] = None 
    penyimpanan_terpakai_byte: int
    kuota_penyimpanan_byte: int
    class Config:
        from_attributes = True

class UserMeResponse(BaseModel):
    id: UUID
    email: EmailStr
    full_name: Optional[str] = None 
    penyimpanan_terpakai_byte: int
    kuota_penyimpanan_byte: int

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    sub: Optional[str] = None


class KonfirmasiDokumen(BaseModel):
    id_label_final: int 
    tags: List[str] = []

class DokumenOut(BaseModel):
    id: UUID
    nama_file_asli: str
    nama_file_sistem: Optional[str] = None
    status: str
    ukuran_byte: int
    waktu_upload: datetime
    id_label_final: Optional[int]
    hasil_klasifikasi: Optional[str] = None
    confidence: Optional[float] = None
    status_klasifikasi: Optional[str] = None
    
    class Config:
        from_attributes = True

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)

class KonfirmasiPayload(BaseModel):
    nama_file_asli: Optional[str] = None
    status_klasifikasi: Optional[str] = None
    tags: List[str] = []
    id_label_final: Optional[int] = None  