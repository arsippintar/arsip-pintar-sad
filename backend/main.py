import os
import io
import uuid
import smtplib
from datetime import datetime, timedelta, timezone
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, status, BackgroundTasks, APIRouter
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer

from sqlalchemy import create_engine, text, func
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field
from passlib.context import CryptContext
from jose import jwt

from minio import Minio
from minio.error import S3Error

# Pastikan impor dari file lokal Anda benar
from database import engine, Base, SessionLocal
from models import User, Dokumen
import models
from typing import Optional, List
import traceback

# Inisialisasi Aplikasi
app = FastAPI(title="Sistem Arsip API SAD22")

# Buat tabel di PostgreSQL (Cukup panggil 1 kali saja di sini)
models.Base.metadata.create_all(bind=engine)

# Konfigurasi CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# KONFIGURASI DATABASE
# ==========================================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ==========================================
# KONFIGURASI MINIO
# ==========================================
MINIO_URL = "10.0.2.129:2000"
MINIO_ACCESS_KEY = "admin_minio"
MINIO_SECRET_KEY = "password_minio"
BUCKET_NAME = "arsip-dokumen"

minio_client = Minio(
    MINIO_URL,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=False
)

if not minio_client.bucket_exists(BUCKET_NAME):
    minio_client.make_bucket(BUCKET_NAME)
    print(f"Bucket '{BUCKET_NAME}' berhasil dibuat.")

# ==========================================
# KONFIGURASI KEAMANAN & JWT (Argon2)
# ==========================================
SECRET_KEY = "rahasia-super-kuat-archiflow-ganti-nanti"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Karena Anda memakai argon2, pastikan sudah 'pip install passlib[argon2] argon2-cffi'
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    # Aturan Baku: Token JWT harus selalu menggunakan zona waktu UTC
    expire = datetime.now(timezone.utc) + (expires_delta if expires_delta else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token tidak valid",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.JWTError:
        raise credentials_exception
        
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(status_code=403, detail="Akses ditolak. Minimal Admin.")
    return current_user

def require_super_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Akses ditolak. Khusus Super Admin.")
    return current_user

class UserRoleUpdate(BaseModel):
    role: str = Field(..., pattern="^(user|admin|super_admin)$")

class UserStatusUpdate(BaseModel):
    is_active: bool

# Skema Pydantic
class UserRegister(BaseModel):
    fullName: str
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., max_length=128)

class UpdateDokumen(BaseModel):
    # Semua dibikin Optional agar user bisa update hanya sebagian kolom saja
    nama_file_asli: Optional[str] = None
    tipe_file: Optional[str] = None
    ukuran_byte: Optional[int] = None
    kategori_prediksi: Optional[str] = None
    confidence_score: Optional[float] = None
    teks_ocr: Optional[str] = None
    status_klasifikasi: Optional[str] = None

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=8, max_length=128)

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

# ==========================================
# KONFIGURASI SMTP
# ==========================================
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "labsifst@gmail.com" 
SENDER_PASSWORD = "utux kxhu kzpo ksgx" 

def send_reset_email(email_to: str, token: str):
    reset_link = f"http://127.0.0.1:5173/reset-password?token={token}"
    msg = MIMEMultipart()
    msg['Subject'] = 'ArchiFlow - Reset Password Anda'
    msg['From'] = SENDER_EMAIL
    msg['To'] = email_to
    
    body = f"""
    Halo,
    Kami menerima permintaan untuk melakukan reset password pada akun ArchiFlow Anda.
    Silakan klik tautan di bawah ini untuk membuat password baru:
    
    {reset_link}
    
    Tautan ini hanya berlaku selama 15 menit.
    """
    msg.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=15) 
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
    except Exception as e:
        print(f"Gagal mengirim email: {e}")

# ==========================================
# ENDPOINT AUTHENTICATION
# ==========================================
# 1. Get Semua User (Hanya Admin & Super Admin)
@app.get("/users/")
def get_semua_user(
    skip: int = 0, 
    limit: int = 50, 
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin) # Proteksi
):
    users = db.query(User).order_by(User.waktu_dibuat.desc()).offset(skip).limit(limit).all()
    total_users = db.query(func.count(User.id)).scalar() or 0
    
    hasil = []
    for u in users:
        hasil.append({
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "is_active": u.is_active,
            "waktu_dibuat": u.waktu_dibuat
        })
        
    return {"total_data": total_users, "data": hasil}

# 2. Update Role User (HANYA Super Admin)
@app.patch("/users/{user_id}/role")
def update_user_role(
    user_id: str,
    data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_super_admin: User = Depends(require_super_admin) # Proteksi Ketat
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")
        
    # Mencegah Super Admin mengubah rolenya sendiri secara tidak sengaja
    if user.id == current_super_admin.id:
        raise HTTPException(status_code=400, detail="Tidak dapat mengubah role diri sendiri")
        
    user.role = data.role
    db.commit()
    return {"message": f"Role berhasil diubah menjadi {data.role}"}

# 3. Update Status Aktif/Nonaktif User (HANYA Super Admin)
@app.patch("/users/{user_id}/status")
def update_user_status(
    user_id: str,
    data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_super_admin: User = Depends(require_super_admin)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")
        
    if user.id == current_super_admin.id:
        raise HTTPException(status_code=400, detail="Tidak dapat menonaktifkan diri sendiri")
        
    user.is_active = data.is_active
    db.commit()
    status_text = "diaktifkan" if data.is_active else "dinonaktifkan"
    return {"message": f"Akun berhasil {status_text}"}

@app.post("/register")
async def register(user: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Email sudah terdaftar")
    
    new_user = User(
        full_name=user.fullName,
        email=user.email,
        hashed_password=get_password_hash(user.password)
    )
    db.add(new_user)
    db.commit()
    return {"message": "Registrasi berhasil", "email": new_user.email}

@app.post("/login")
async def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Email atau password salah")
    
    access_token = create_access_token(data={"sub": db_user.email})
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "fullName": db_user.full_name
    }

@app.get("/users/me")
async def read_users_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email
    }

# ==========================================
# ENDPOINT DOKUMEN & ARSIP
# ==========================================
@app.get("/")
def read_root():
    return {"message": "API Sistem Arsip SAD22 Berjalan Lancar"}

@app.get("/health")
def health_check():
    status_db = "disconnected"
    status_storage = "disconnected"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            status_db = "connected"
    except Exception: pass

    try:
        if minio_client.bucket_exists(BUCKET_NAME):
            status_storage = "connected"
    except Exception: pass

    return {"database": status_db, "storage": status_storage}

# ==========================================
# ENDPOINT UPLOAD DOKUMEN (MULTI-FILE & FILTER EKSTENSI)
# ==========================================
@app.post("/upload/")
async def upload_dokumen(
    # Kita kunci namanya wajib 'files' untuk menerima upload ganda
    files: List[UploadFile] = File(...), 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user) 
):
    hasil_sukses = []
    hasil_gagal = []

    # Tidak ada lagi allowed_extensions. SEMUA FILE DITERIMA!
    # Tidak ada lagi batasan MAX_FILE_SIZE. UKURAN BEBAS!

    for file in files:
        try:
            # 1. Pastikan ukuran file terbaca dengan sempurna (baik di RAM maupun Disk)
            file.file.seek(0, os.SEEK_END)
            file_size = file.file.tell()
            file.file.seek(0) # Wajib dikembalikan ke 0 agar MinIO bisa membaca dari awal
            
            logger.info(f"Mulai memproses file: {file.filename} | Ukuran: {file_size} bytes")

            # 2. Ekstrak Ekstensi (Atau beri nama .bin jika file tidak punya ekstensi)
            unik_id = str(uuid.uuid4())
            if "." in file.filename:
                file_extension = file.filename.split(".")[-1].lower()
            else:
                file_extension = "bin"
                
            minio_object_name = f"{unik_id}.{file_extension}"
            
            # 3. Upload ke MinIO (part_size 10MB adalah standar aman untuk file raksasa & kecil)
            minio_client.put_object(
                bucket_name=BUCKET_NAME, 
                object_name=minio_object_name, 
                data=file.file,
                length=file_size, 
                part_size=10*1024*1024, 
                content_type=file.content_type
            )
            
            # 4. Simpan ke Database
            new_doc = Dokumen(
                id=unik_id,
                nama_file_asli=file.filename,
                minio_object_name=minio_object_name,
                tipe_file=file.content_type,
                ukuran_byte=file_size,
                uploader_id=current_user.id 
            )
            db.add(new_doc)
            
            hasil_sukses.append(file.filename)
            logger.info(f"SUKSES: File {file.filename} berhasil disimpan ke MinIO dan Database.")
            
        except Exception as e:
            # ==========================================
            # LOGGING ERROR LENGKAP (Akan muncul di Terminal Anda)
            # ==========================================
            error_detail = traceback.format_exc()
            logger.error(f"GAGAL UPLOAD FILE '{file.filename}':\n{error_detail}")
            
            # Kembalikan pesan error ke Frontend
            hasil_gagal.append({
                "file": file.filename,
                "error": str(e)
            })
            
    # Simpan semua data database sekaligus
    try:
        db.commit()
    except Exception as db_err:
        error_detail = traceback.format_exc()
        logger.error(f"GAGAL COMMIT KE DATABASE:\n{error_detail}")
        db.rollback()
    
    return {
        "message": f"Selesai memproses {len(files)} file.",
        "total_sukses": len(hasil_sukses),
        "total_gagal": len(hasil_gagal),
        "sukses": hasil_sukses,
        "gagal": hasil_gagal
    }

@app.get("/dokumen/")
def get_semua_dokumen(
    skip: int = 0, 
    limit: int = 20, 
    query: Optional[str] = None, # Tambahkan parameter search
    status: Optional[str] = None,  # Tambahkan parameter status
    db: Session = Depends(get_db)
):
    # Base Query
    print(f"DEBUG: Mencari dokumen dengan kata kunci: {query}, status: {status}")
    db_query = db.query(Dokumen)

    # Logika Pencarian: jika ada query, filter berdasarkan nama file
    if query:
        db_query = db_query.filter(Dokumen.nama_file_asli.ilike(f"%{query}%"))

    # Filter berdasarkan status jika disediakan
    if status == "pending":
        db_query = db_query.filter(Dokumen.status_klasifikasi.notin_(["Confirmed", "Terkonfirmasi"]))

    # Hitung total data berdasarkan filter (untuk pagination frontend)
    total_data = db_query.count()
    
    # Ambil data dengan urutan terbaru, offset, dan limit
    dokumens = db_query.order_by(Dokumen.waktu_upload.desc()).offset(skip).limit(limit).all()
    
    hasil = []
    for doc in dokumens:
        # Mapping kategori berdasarkan kategori_prediksi (contoh sederhana)
        kategori_map = {
            "Transkrip Nilai": {"nama_kategori": "Transkrip Nilai", "id_kategori": 3},
            # Tambahkan mapping lainnya jika diperlukan
        }
        kategori = kategori_map.get(doc.kategori_prediksi, {"nama_kategori": doc.kategori_prediksi or "Uncategorized", "id_kategori": 0})
        
        hasil.append({
            "id": doc.id,
            "nama_file_asli": doc.nama_file_asli,
            "nama_file_sistem": doc.minio_object_name,  # Asumsi sama
            "tipe_file": doc.tipe_file,
            "waktu_upload": doc.waktu_upload.isoformat(),
            "id": doc.id,
            "uploader_id": doc.uploader_id,
            "minio_object_name": doc.minio_object_name,
            "ukuran_byte": doc.ukuran_byte,
            "is_deleted": False,  # Asumsi
            "deleted_at": None,
            "kategori": kategori,
            "metadata_ai": {
                "status_klasifikasi": doc.status_klasifikasi,
                "id_dokumen": doc.id,
                "confidence_score": doc.confidence_score,
                "teks_ocr": doc.teks_ocr
            }
        })
        
    return hasil

@app.get("/download/{dokumen_id}")
def download_dokumen(dokumen_id: str, db: Session = Depends(get_db)):
    dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id).first()
    if not dokumen:
        raise HTTPException(status_code=404, detail="Metadata dokumen tidak ditemukan")
    
    try:
        file_stream = minio_client.get_object(BUCKET_NAME, dokumen.minio_object_name)
        return StreamingResponse(
            file_stream, 
            media_type=dokumen.tipe_file,
            headers={"Content-Disposition": f'attachment; filename="{dokumen.nama_file_asli}"'}
        )
    except S3Error as e:
        raise HTTPException(status_code=500, detail=f"File fisik gagal diakses: {e}")

# ==========================================
# ENDPOINT RESET PASSWORD
# ==========================================
@app.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == request.email).first()
    if not user:
        return {"message": "Jika email terdaftar, tautan reset telah dikirim."}
    
    reset_token = create_access_token(
        data={"sub": user.email, "type": "reset"},
        expires_delta=timedelta(minutes=15) 
    )
    
    background_tasks.add_task(send_reset_email, user.email, reset_token)
    return {"message": "Jika email terdaftar, tautan reset telah dikirim."}

@app.post("/reset-password")
async def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(request.token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        
        if email is None or payload.get("type") != "reset":
            raise HTTPException(status_code=400, detail="Token tidak valid")
            
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(status_code=404, detail="User tidak ditemukan")
            
        user.hashed_password = get_password_hash(request.new_password)
        db.commit()
        return {"message": "Password berhasil diubah. Silakan login."}
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=400, detail="Token sudah kedaluwarsa")
    except jwt.JWTError:
        raise HTTPException(status_code=400, detail="Token tidak valid")



# Mencari dokumen berdasarkan nama atau status
@app.get("/dokumen/search/")
def search_dokumen(
    query: str = None, 
    status: str = None, 
    skip: int = 0, 
    limit: int = 20, 
    db: Session = Depends(get_db)
):
    db_query = db.query(Dokumen).order_by(Dokumen.waktu_upload.desc())
    
    if query:
        db_query = db_query.filter(Dokumen.nama_file_asli.ilike(f"%{query}%"))
    if status:
        db_query = db_query.filter(Dokumen.status_klasifikasi == status)
        
    total_data = db_query.count()
    dokumens = db_query.offset(skip).limit(limit).all()
    
    hasil = []
    for doc in dokumens:
        hasil.append({
            "id": doc.id,
            "nama_file_asli": doc.nama_file_asli,
            "status_klasifikasi": doc.status_klasifikasi,
            "waktu_upload": doc.waktu_upload,
            "uploader": {"full_name": doc.uploader.full_name if doc.uploader else "System"}
        })
        
    return {
        "total_data": total_data,
        "skip": skip,
        "limit": limit,
        "data": hasil
    }

# Menghapus dokumen (Database & MinIO)
@app.delete("/dokumen/{dokumen_id}")
async def delete_dokumen(dokumen_id: str, db: Session = Depends(get_db)):
    dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id).first()
    if not dokumen:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")
    try:
        # Hapus dari MinIO
        minio_client.remove_object(BUCKET_NAME, dokumen.minio_object_name)
        # Hapus dari Postgres
        db.delete(dokumen)
        db.commit()
        return {"message": "Dokumen berhasil dihapus"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Gagal menghapus: {e}")
    
# # Hanya "admin" dan "super_admin" yang diizinkan memanggil endpoint ini
# @app.delete("/dokumen/{dokumen_id}")
# async def delete_dokumen(
#     dokumen_id: str, 
#     db: Session = Depends(get_db),
#     current_admin: User = Depends(require_admin) # <--- PERUBAHAN DI SINI
# ):
#     dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id).first()
#     if not dokumen:
#         raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")
#     try:
#         minio_client.remove_object(BUCKET_NAME, dokumen.minio_object_name)
#         db.delete(dokumen)
#         db.commit()
#         return {"message": "Dokumen berhasil dihapus oleh Admin"}
#     except Exception as e:
#         db.rollback()
#         raise HTTPException(status_code=500, detail=f"Gagal menghapus: {e}")
    

class UpdateUser(BaseModel):
    full_name: str

@app.patch("/users/update-me")
async def update_profile(data: UpdateUser, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_user.full_name = data.full_name
    db.commit()
    db.refresh(current_user)
    return {"message": "Profil diperbarui", "user": current_user.full_name}

# ==========================================
# 1. ENDPOINT UPDATE DOKUMEN (PATCH)
# ==========================================
@app.patch("/dokumen/{dokumen_id}")
async def update_dokumen(
    dokumen_id: str, 
    data: UpdateDokumen, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user) # Pastikan user sudah login
):
    # Cari dokumen di database
    dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id).first()
    if not dokumen:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")
    
    # Ambil data yang dikirim user, abaikan yang tidak dikirim (None)
    update_data = data.model_dump(exclude_unset=True)
    
    # Update atribut dokumen secara dinamis
    for key, value in update_data.items():
        setattr(dokumen, key, value)
        
    db.commit()
    db.refresh(dokumen)
    
    return {"message": "Dokumen berhasil diperbarui", "dokumen_id": dokumen.id}

# ==========================================
# 2. ENDPOINT UBAH PASSWORD (Bagi yang sudah login)
# ==========================================
@app.post("/users/change-password")
async def change_password(
    request: ChangePasswordRequest, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # Verifikasi password lama
    if not verify_password(request.old_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Password lama Anda salah")
    
    # Update dengan password baru (hash terlebih dahulu)
    current_user.hashed_password = get_password_hash(request.new_password)
    db.commit()
    
    return {"message": "Password berhasil diubah"}

# ==========================================
# 3. ENDPOINT LOGOUT
# ==========================================
@app.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    # PENTING: Dalam sistem keamanan JWT (Stateless), Logout sebenarnya 100% 
    # dilakukan dengan menghapus Token di sisi Klien/Frontend (localStorage.clear()).
    # Endpoint ini kita buat sebagai formalitas atau jika ke depannya 
    # Anda ingin menambahkan fitur "Blacklist Token" di Redis.
    return {"message": "Logout berhasil. Sesi diakhiri."}

# ==========================================
# 4. PERBAIKAN ENDPOINT SEARCH DOKUMEN
# ==========================================
@app.get("/dokumen/search/")
def search_dokumen(query: str = None, status: str = None, db: Session = Depends(get_db)):
    db_query = db.query(Dokumen).order_by(Dokumen.waktu_upload.desc())
    
    if query:
        db_query = db_query.filter(Dokumen.nama_file_asli.ilike(f"%{query}%"))
    if status:
        db_query = db_query.filter(Dokumen.status_klasifikasi == status)
        
    dokumens = db_query.all()
    hasil = []
    
    # Kita format manual seperti get_semua_dokumen agar relasi uploader terbaca
    for doc in dokumens:
        hasil.append({
            "id": doc.id,
            "nama_file_asli": doc.nama_file_asli,
            "minio_object_name": doc.minio_object_name,
            "tipe_file": doc.tipe_file,
            "ukuran_byte": doc.ukuran_byte,
            "kategori_prediksi": doc.kategori_prediksi,
            "status_klasifikasi": doc.status_klasifikasi,
            "waktu_upload": doc.waktu_upload,
            "uploader": {
                "full_name": doc.uploader.full_name if doc.uploader else "System"
            }
        })
    return hasil

# ==========================================
# ENDPOINT RE-UPLOAD / REPLACE FILE DOKUMEN
# ==========================================
@app.put("/dokumen/{dokumen_id}/file")
async def reupload_dokumen_file(
    dokumen_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user) # Pastikan yang upload adalah user yang login
):
    # 1. Cari dokumen di database
    dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id).first()
    if not dokumen:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")

    # 2. Hapus file lama di MinIO (Penting untuk menghemat storage)
    try:
        minio_client.remove_object(BUCKET_NAME, dokumen.minio_object_name)
    except Exception as e:
        print(f"Peringatan: Gagal menghapus file lama di MinIO (mungkin sudah hilang): {e}")
        # Kita biarkan lanjut (pass) meskipun gagal hapus file lama

    # 3. Siapkan nama unik untuk file baru di MinIO
    file_extension = file.filename.split(".")[-1]
    # Kita tambahkan string acak di belakang ID dokumen agar namanya benar-benar baru
    # Ini mencegah isu "cache" pada browser saat mendownload file yang namanya sama
    new_minio_object_name = f"{dokumen.id}_{uuid.uuid4().hex[:8]}.{file_extension}"

    # 4. Hitung ukuran file baru
    file.file.seek(0, os.SEEK_END)
    file_size = file.file.tell()
    file.file.seek(0)

    # 5. Upload file baru ke MinIO
    try:
        minio_client.put_object(
            BUCKET_NAME, 
            new_minio_object_name, 
            file.file,
            length=file_size, 
            part_size=10*1024*1024, 
            content_type=file.content_type
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal upload file baru ke MinIO: {str(e)}")

    # 6. Update HANYA metadata fisik di PostgreSQL (Biarkan metadata klasifikasi tetap utuh)
    dokumen.nama_file_asli = file.filename
    dokumen.minio_object_name = new_minio_object_name
    dokumen.tipe_file = file.content_type
    dokumen.ukuran_byte = file_size
    
    # Opsional: Perbarui waktu upload menjadi waktu saat re-upload (UTC+7 / WIB)
    wib_timezone = timezone(timedelta(hours=7))
    dokumen.waktu_upload = datetime.now(wib_timezone)

    db.commit()
    db.refresh(dokumen)

    return {
        "message": "File dokumen berhasil diganti", 
        "dokumen_id": dokumen.id,
        "nama_file_baru": dokumen.nama_file_asli
    }

@app.get("/dashboard/stats")
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Hitung total dokumen
    total_dokumen = db.query(func.count(Dokumen.id)).scalar() or 0
    
    # 2. Hitung dokumen yang butuh review (Pending Classification)
    pending_dokumen = db.query(func.count(Dokumen.id)).filter(
        Dokumen.status_klasifikasi == "pending"
    ).scalar() or 0
    
    # 3. Hitung total storage yang terpakai (dalam Bytes)
    total_storage_bytes = db.query(func.sum(Dokumen.ukuran_byte)).scalar() or 0
    
    # Konversi bytes ke satuan yang lebih mudah dibaca (MB / GB)
    if total_storage_bytes > (1024 ** 3):
        storage_formatted = f"{(total_storage_bytes / (1024 ** 3)):.2f} GB"
    else:
        storage_formatted = f"{(total_storage_bytes / (1024 ** 2)):.2f} MB"

    # Opsional: Jika Anda ingin menghitung total user (Hanya Super Admin yang bisa lihat)
    total_users = 0
    if current_user.role in ["admin", "super_admin"]:
        total_users = db.query(func.count(User.id)).scalar() or 0

    return {
        "total_documents": total_dokumen,
        "pending_classification": pending_dokumen,
        "storage_used_bytes": total_storage_bytes,
        "storage_used_formatted": storage_formatted,
        "total_users": total_users,
        "user_role": current_user.role
    }

class UserPermissionsUpdate(BaseModel):
    can_create: Optional[bool] = None
    can_read: Optional[bool] = None
    can_update: Optional[bool] = None
    can_delete: Optional[bool] = None

@app.patch("/users/{user_id}/permissions")
def update_user_permissions(
    user_id: str,
    data: UserPermissionsUpdate,
    db: Session = Depends(get_db),
    current_super_admin: User = Depends(require_super_admin)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")
        
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(user, key, value)
        
    db.commit()
    return {"message": "Izin akses berhasil diperbarui"}