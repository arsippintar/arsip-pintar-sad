# ----------------------------------------------------------------- BARU ----------------------------------------------------------------- 
from http.client import responses
import os
import io
import uuid
import re
import joblib
import smtplib
from datetime import datetime, timedelta, timezone
from typing import List, Optional

# Third Party
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
from dotenv import load_dotenv
from jose import jwt
from passlib.context import CryptContext
from minio import Minio
from minio.commonconfig import CopySource
from sqlalchemy import create_engine, text, or_, func
from sqlalchemy.orm import Session, joinedload
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, status, BackgroundTasks, Response, Cookie
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import StreamingResponse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Local Modules
import models
from database import engine, SessionLocal, Base
from models import (
    User, Label, Dokumen, MetadataOCRAI, Tag
)

from schemas import (
    UserBase, UserLogin, UserRegister, UserOut, UserMeResponse, Token, TokenPayload,KonfirmasiPayload, 
    ForgotPasswordRequest, ResetPasswordRequest,
    DokumenOut,  # ← tambahkan ini
)

#klasifikasi
import io
import uuid

from fastapi import BackgroundTasks
from database import SessionLocal
from ml_model.classifier import classify_text

from ml_model.pdf_extractor import (
    extract_text_from_pdf_bytes
)




# Load Environment Variables
load_dotenv()

app = FastAPI(title="Sistem Arsip Pintar API - SAD22")

SECRET_KEY = os.getenv("SECRET_KEY", "rahasia-untuk-testing-saja")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10")) 
REFRESH_TOKEN_EXPIRE_DAYS= int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "1")) 

SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD")

MINIO_URL = os.getenv("MINIO_URL", "localhost:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "admin_minio")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "password_minio")
BUCKET_NAME = os.getenv("BUCKET_NAME", "arsip-dokumen")

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

minio_client = Minio(
    MINIO_URL,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=False # Ubah ke True jika nanti pakai HTTPS
)

if not minio_client.bucket_exists(BUCKET_NAME):
    minio_client.make_bucket(BUCKET_NAME)
    print(f"Bucket '{BUCKET_NAME}' berhasil dibuat.")

try:
    svm_model = joblib.load("./ml_model/model_arsip_svm.pkl")
    print("Model SVM berhasil dimuat!")
except Exception as e:
    svm_model = None
    print(f"Peringatan: Model SVM gagal dimuat. Error: {e}")

# Perintah ini akan otomatis membuat tabel di PostgreSQL jika belum ada
models.Base.metadata.create_all(bind=engine)


allowed_origins_str = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173")
origins = allowed_origins_str.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins, # Di tahap produksi nanti ganti dengan IP frontend Anda
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def create_refresh_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token tidak valid atau kadaluarsa",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.JWTError:
        raise credentials_exception
        
    # Sesuai models.py: kolom 'id' adalah UUID
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user

def bersihkan_teks(teks):
    return re.sub(r'[^a-z\s]', '', str(teks).lower())



def send_reset_email(email_to: str, token: str):
    # Ambil variabel dari env atau gunakan default (menyesuaikan screenshot kamu)
    app_name = os.getenv("VITE_APP_NAME", "Arsip Pintar")
    app_description = os.getenv("VITE_APP_DESCRIPTION", "AI-driven classification and archival")
    
    # Logika link reset
    protocol = os.getenv("FRONTEND_PROTOCOL", "https")
    host = os.getenv("FRONTEND_HOST", "aziz-sad.61262.online")
    port = os.getenv("FRONTEND_PORT")
    path = os.getenv("FRONTEND_RESET_PATH", "/reset-password")
    port_suffix = f":{port}" if port else ""
    reset_link = f"{protocol}://{host}{port_suffix}{path}?token={token}"

    msg = MIMEMultipart("alternative")
    msg['Subject'] = f'Password Reset - {app_name}'
    msg['From'] = f"{app_name} <{SENDER_EMAIL}>"
    msg['To'] = email_to

    # Template HTML dengan desain Card sesuai gambar referensi
    html_body = f"""
    <html>
    <head>
        <style>
            .btn-blue:hover {{ background-color: #1d4ed8 !important; }}
        </style>
    </head>
    <body style="background-color: #f3f4f6; padding: 40px 10px; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0;">
        <div style="max-width: 500px; margin: 0 auto;">

            <div style="background-color: white; border-radius: 16px; padding: 40px; text-align: center; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);">
                <h1 style="color: #111827; font-size: 28px; margin-top: 0; margin-bottom: 10px; font-weight: 600;">Password Reset</h1>
                
                <p style="color: #4b5563; font-size: 16px; line-height: 24px; margin-bottom: 30px;">
                    Sepertinya Anda lupa password untuk akun <b>{app_name}</b>. Jika benar, klik tombol di bawah untuk mereset password Anda.
                </p>

                <div style="margin-bottom: 30px;">
                    <a href="{reset_link}" class="btn-blue" 
                       style="background-color: #2563eb; color: white; padding: 14px 32px; text-decoration: none; border-radius: 8px; font-weight: 600; display: inline-block; font-size: 16px;">
                       Reset My Password
                    </a>
                </div>

                <p style="color: #6b7280; font-size: 14px;">
                    Jika Anda tidak merasa melakukan permintaan ini, abaikan email ini dengan aman.
                </p>
            </div>

            <div style="text-align: center; margin-top: 30px; color: #9ca3af; font-size: 12px;">
                <p style="margin-bottom: 5px;">{app_name} - {app_description}</p>
                <p>Jika tombol bermasalah, klik link berikut:<br>
                <a href="{reset_link}" style="color: #2563eb; word-break: break-all;">{reset_link}</a></p>
                <p style="margin-top: 20px;">Powered by Tim SAD 202622</p>
            </div>
        </div>
    </body>
    </html>
    """
    msg.attach(MIMEText(html_body, 'html'))

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=15) # Tambahkan timeout
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
        print(f"Sukses! Email reset terkirim ke {email_to}")
    except Exception as e:
        print(f"Gagal kirim email: {e}")    

def proses_ekstraksi_dokumen(dokumen_id: str, db: Session):
    metadata = db.query(MetadataAI).filter(MetadataAI.id_dokumen == dokumen_id).first()
    dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id).first()
    
    if not metadata or not dokumen: return
    
    metadata.status_klasifikasi = "Diproses (Processing)"
    db.commit()
    
    try:
        response = minio_client.get_object(BUCKET_NAME, dokumen.minio_object_name)
        file_bytes = response.read()
        response.close()
        
        teks_hasil = ""
        # Extraction Logic
        if dokumen.nama_file_asli.lower().endswith('.pdf'):
            pdf_doc = fitz.open(stream=file_bytes, filetype="pdf")
            for page in pdf_doc:
                teks_hasil += page.get_text()
            if len(teks_hasil.strip()) < 20:
                teks_hasil = ""
                for page in pdf_doc:
                    pix = page.get_pixmap()
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    teks_hasil += pytesseract.image_to_string(img)
        else:
            img = Image.open(io.BytesIO(file_bytes))
            teks_hasil = pytesseract.image_to_string(img)
            
        teks_hasil = teks_hasil.strip()
        
        # ML Logic
        status_dokumen = "Gagal: Teks kosong"
        skor_maksimal = 0.0
        id_kategori = None
        nama_sistem_baru = dokumen.minio_object_name
        
        if svm_model and teks_hasil:
            teks_bersih = bersihkan_teks(teks_hasil)
            prediksi_kategori = svm_model.predict([teks_bersih])[0]
            skor_maksimal = max(svm_model.predict_proba([teks_bersih])[0])
            status_dokumen = "Terklasifikasi (Classified)" if skor_maksimal >= 0.80 else "Perlu Tinjauan (Needs Review)"
            
            kat_db = db.query(KategoriMaster).filter(KategoriMaster.nama_kategori.ilike(f"%{prediksi_kategori}%")).first()
            if not kat_db:
                kat_db = KategoriMaster(nama_kategori=prediksi_kategori)
                db.add(kat_db); db.flush()
            id_kategori = kat_db.id_kategori

            # Rename Logic
            now = datetime.now()
            ext = dokumen.nama_file_asli.split('.')[-1]
            nama_sistem_baru = f"{now.year}_{now.month:02}_ARSP_{prediksi_kategori}_{dokumen.id[:6]}.{ext}".replace(" ", "_")
            minio_client.copy_object(BUCKET_NAME, nama_sistem_baru, CopySource(BUCKET_NAME, dokumen.minio_object_name))
            minio_client.remove_object(BUCKET_NAME, dokumen.minio_object_name)
            
        dokumen.minio_object_name = nama_sistem_baru
        dokumen.id_kategori_svm = id_kategori
        metadata.teks_ocr = teks_hasil
        metadata.confidence_score = float(skor_maksimal)
        metadata.status_klasifikasi = status_dokumen
        db.commit()
    except Exception as e:
        db.rollback()
        metadata.status_klasifikasi = f"Error: {str(e)}"[:50]
        db.commit()

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {"pdf", "docx", "jpg", "jpeg", "png"}

DB_URL = "postgresql+psycopg://admin_sad:password_db@100.100.30.51:2432/arsip_db"

try:
    engine = create_engine(DB_URL)
except Exception as e:
    print(f"Error koneksi DB: {e}")




@app.get("/")
def read_root():
    return {"message": "API Sistem Arsip SAD22 Berjalan Lancar"}

@app.get("/health")
def health_check():
    """Endpoint untuk mengecek koneksi ke Postgres dan MinIO"""
    status = {"database": "disconnected", "storage": "disconnected"}
    
    # Cek Postgres
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            status["database"] = "connected"
    except Exception:
        pass

    # Cek MinIO
    try:
        if minio_client.bucket_exists(BUCKET_NAME):
            status["storage"] = "connected"
    except Exception:
        pass

    return status




@app.post("/register", response_model=UserOut)
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    # 1. Cek duplikasi email
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Email sudah terdaftar")
    
    # 2. Buat User baru (Sesuaikan nama kolom models.py)
    new_user = User(
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),
        penyimpanan_terpakai_byte=0,
        kuota_penyimpanan_byte=10 * 1024 * 1024 * 1024 # Default 10GB
    )
    
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Gagal menyimpan user")


@app.post("/login", response_model=Token)
async def login(credentials: UserLogin, response: Response, db: Session = Depends(get_db)):
    # 1. Cari user berdasarkan email
    user = db.query(User).filter(User.email == credentials.email).first()
    
    # 2. Verifikasi password (Sesuaikan nama kolom: password_hash)
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email atau password salah")
    
    # 3. Buat JWT dengan 'sub' berisi UUID User
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    cookie_max_age = REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600

    user.refresh_token = refresh_token
    db.commit()

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,   # KUNCI: JS tidak bisa baca ini
        secure=False,     # Hanya lewat HTTPS nanti di set True #PENTING
        samesite="lax",  # Proteksi CSRF
        # samesite="none",
        max_age=cookie_max_age,
        path="/",
    )

    
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/logout")
async def logout(
    response: Response, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user) # Pastikan user login dulu sebelum logout
):
    # 1. Hapus refresh token di database (Revocation)
    current_user.refresh_token = None
    db.commit()

    # 2. Hapus cookie di browser
    response.delete_cookie(
        key="refresh_token",
        httponly=True,
        samesite="lax",
        secure=False,     # Hanya lewat HTTPS nanti di set True #PENTING
        # Jika di production pakai https, tambahkan secure=True
    )

    return {"message": "Berhasil logout dan sesi telah dihapus"}

@app.post("/refresh")
async def refresh_access_token(
    refresh_token: str = Cookie(None), 
    db: Session = Depends(get_db)
):
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token missing")

    try:
        # 1. Decode token untuk ambil User ID
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        
        if not user_id or payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        # 2. COCOKKAN DENGAN DATABASE (Kunci Keamanan)
        user = db.query(User).filter(User.id == user_id).first()
        if not user or user.refresh_token != refresh_token:
            raise HTTPException(status_code=401, detail="Refresh token revoked or mismatch")

        # 3. Buat Access Token baru
        new_access_token = create_access_token(data={"sub": str(user.id)})

        return {"access_token": new_access_token, "token_type": "bearer"}

    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Refresh token expired")

@app.get("/users/me", response_model=UserMeResponse)
async def get_my_profile(current_user: User = Depends(get_current_user)):
    # current_user diambil dari token yang dikirim via Header Authorization
    return current_user

@app.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == request.email).first()
    
    if user:
        hash_fragment = user.password_hash[-10:]
        # Buat token reset (berlaku 15 menit)
        token = create_access_token(
            data={"sub": str(user.id), "type": "reset", "ph": hash_fragment}, 
            expires_delta=timedelta(minutes=15)
        )

        print(f"\n🔑 DEBUG RESET TOKEN: {token}\n")
        # Kirim email di latar belakang (Non-blocking)
        background_tasks.add_task(send_reset_email, user.email, token)
        
    return {"message": "Jika email terdaftar, instruksi reset telah dikirim."}

@app.post("/reset-password")
async def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(request.token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        token_hash_fragment = payload.get("ph")
        
        if payload.get("type") != "reset":
            raise HTTPException(status_code=400, detail="Tipe token tidak valid")
            
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User tidak ditemukan")

        current_hash_fragment = user.password_hash[-10:]
        if token_hash_fragment != current_hash_fragment:
            raise HTTPException(
                status_code=400, 
                detail="Token sudah kadaluarsa atau sudah pernah digunakan sebelumnya"
            )
            
        # Update kolom password_hash
        user.password_hash = get_password_hash(request.new_password)
        db.commit()
        
        return {"message": "Password berhasil diperbarui"}
    except jwt.JWTError:
        raise HTTPException(status_code=400, detail="Token kadaluarsa atau tidak valid")


# ================== CONFIG ==================
ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB


# ================== ENDPOINT ==================
@app.post("/upload")
async def upload_dokumen(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    hasil = []
    total_size = 0
    file_contents = []

    # ================== STEP 1: BACA SEMUA FILE ==================
    for f in files:
        content = await f.read()
        size = len(content)

        file_contents.append((f, content, size))
        total_size += size

    # ================== STEP 2: CEK KUOTA ==================
    if current_user.penyimpanan_terpakai_byte + total_size > current_user.kuota_penyimpanan_byte:
        raise HTTPException(status_code=400, detail="Kuota tidak cukup")

    # ================== STEP 3: PROSES PER FILE ==================
    for file, content, size in file_contents:
        minio_name = None  # untuk cleanup kalau gagal

        try:
            ext = file.filename.split(".")[-1].lower()

            # 🔹 validasi ekstensi
            if ext not in ALLOWED_EXTENSIONS:
                hasil.append({
                    "file": file.filename,
                    "status": "failed",
                    "error": "Format tidak didukung"
                })
                continue

            # 🔹 validasi ukuran
            if size > MAX_FILE_SIZE:
                hasil.append({
                    "file": file.filename,
                    "status": "failed",
                    "error": "Ukuran melebihi 5MB"
                })
                continue

            file_id = uuid.uuid4()
            minio_name = f"{file_id}.{ext}"

            # ================== UPLOAD KE MINIO ==================
            minio_client.put_object(
                BUCKET_NAME,
                minio_name,
                io.BytesIO(content),
                size,
                content_type=file.content_type
            )

            # ================== SIMPAN DATABASE ==================
            dokumen = Dokumen(
                id=file_id,
                id_user=current_user.id,
                nama_file_asli=file.filename,
                nama_file_sistem=minio_name,
                path_minio=minio_name,
                tipe_file=file.content_type,
                ukuran_byte=size,
                status="uploaded"
            )

            db.add(dokumen)

            # update kuota user
            current_user.penyimpanan_terpakai_byte += size

            db.commit()
            db.refresh(dokumen)
            background_tasks.add_task(
                proses_klasifikasi_dokumen,
                str(dokumen.id)
            )

            hasil.append({
                "file": file.filename,
                "status": "success",
                "id": str(file_id)
            })

        except Exception as e:
            db.rollback()

            # 🔥 cleanup MinIO kalau DB gagal
            if minio_name:
                try:
                    minio_client.remove_object(BUCKET_NAME, minio_name)
                except:
                    pass

            print("ERROR UPLOAD:", str(e))

            hasil.append({
                "file": file.filename,
                "status": "failed",
                "error": str(e)
            })

    return {
        "message": "Upload selesai",
        "total": len(hasil),
        "data": hasil
    }

# def proses_klasifikasi_dokumen(dokumen_id: str):

#     db = SessionLocal()

#     try:

#         dokumen = db.query(Dokumen).filter(
#             Dokumen.id == dokumen_id
#         ).first()

#         if not dokumen:
#             return

#         # ================= DOWNLOAD PDF DARI MINIO =================
#         response = minio_client.get_object(
#             BUCKET_NAME,
#             dokumen.path_minio
#         )

#         pdf_bytes = response.read()

#         response.close()
#         response.release_conn()

#         # ================= PDF -> TEXT =================
#         teks_hasil = extract_text_from_pdf_bytes(pdf_bytes)

#         if not teks_hasil:

#             dokumen.status_klasifikasi = "failed"

#             db.commit()

#             return

#         # ================= KLASIFIKASI =================
#         hasil = classify_text(teks_hasil)

#         # ================= CARI LABEL =================
#         label_name = hasil["label"].strip().upper()

#         label_db = db.query(Label).filter(
#             func.upper(Label.nama_label) == label_name
#         ).first()

#         if not label_db:
#             label_db = Label(nama_label=label_name)
#             db.add(label_db)
#             db.flush()

#         # ================== RENAME OTOMATIS ==================
#         ext = dokumen.nama_file_asli.split(".")[-1].lower()
#         tanggal = dokumen.waktu_upload.strftime("%Y%m%d")
#         id_pendek = str(dokumen.id)[:8].upper()
#         label_bersih = hasil["label"].replace(" ", "_").upper()
#         nama_baru = f"{label_bersih}_{id_pendek}_{tanggal}.{ext}"
#         dokumen.nama_file_sistem = nama_baru
#         # ================= SIMPAN METADATA OCR AI =================
#         existing_meta = db.query(MetadataOCRAI).filter(
#             MetadataOCRAI.id_dokumen == dokumen.id
#         ).first()

#         if existing_meta:
#             # Update yang sudah ada
#             existing_meta.id_label_prediksi = label_db.id_label if label_db else None
#             existing_meta.teks_ocr_raw = teks_hasil[:10000]
#             existing_meta.hasil_akurasi = hasil["confidence"]
#         else:
#             # Buat baru
#             metadata_ai = MetadataOCRAI(
#                 id_dokumen=dokumen.id,
#                 id_label_prediksi=(label_db.id_label if label_db else None),
#                 teks_ocr_raw=teks_hasil[:10000],
#                 hasil_akurasi=hasil["confidence"],
#                 is_manually_labeled=False
#             )
#             db.add(metadata_ai)

#         dokumen.nama_file_sistem = nama_baru
#         dokumen.status_klasifikasi = hasil["status"]
#         db.commit()

#         print(
#             f"[KLASIFIKASI] "
#             f"{dokumen.nama_file_asli} "
#             f"-> {hasil['label']}"
#         )

#     except Exception as e:

#         db.rollback()

#         print("ERROR KLASIFIKASI:", str(e))

#     finally:

#         db.close()

def proses_klasifikasi_dokumen(dokumen_id: str):
    db = SessionLocal()

    try:
        dokumen = db.query(Dokumen).filter(
            Dokumen.id == dokumen_id
        ).first()

        if not dokumen:
            print(f"[KLASIFIKASI] Dokumen tidak ditemukan: {dokumen_id}")
            return

        # ================= DOWNLOAD PDF DARI MINIO =================
        response = None

        try:
            response = minio_client.get_object(
                BUCKET_NAME,
                dokumen.path_minio
            )
            pdf_bytes = response.read()
        finally:
            if response:
                response.close()
                response.release_conn()

        # ================= PDF -> TEXT =================
        teks_hasil = extract_text_from_pdf_bytes(pdf_bytes)

        if not teks_hasil or not teks_hasil.strip():
            dokumen.status_klasifikasi = "failed"
            db.commit()

            print(
                f"[KLASIFIKASI] GAGAL: teks kosong untuk "
                f"{dokumen.nama_file_asli}"
            )
            return

        teks_hasil = teks_hasil.strip()

        # ================= KLASIFIKASI =================
        hasil = classify_text(teks_hasil)

        print("HASIL CLASSIFY:", hasil)

        if not hasil:
            raise ValueError("classify_text mengembalikan hasil kosong")

        raw_label = hasil.get("label")
        confidence = hasil.get("confidence", 0)
        status_hasil = hasil.get("status", "classified")

        if not raw_label:
            raise ValueError(f"Label hasil klasifikasi kosong. Hasil: {hasil}")

        # ================= NORMALISASI LABEL =================
        label_name = raw_label.strip().upper()

        # Mapping supaya output model tetap cocok dengan tabel labels
        label_mapping = {
            "TRANSKRIP NILAI": "TRANSKRIP",
            "TRANSKRIP SEMENTARA": "TRANSKRIP",
            "TRANSKRIP": "TRANSKRIP",

            "KRS": "KRS",
            "KARTU RENCANA STUDI": "KRS",

            "KHS": "KHS",
            "KARTU HASIL STUDI": "KHS",

            "SERTIFIKAT": "SERTIFIKAT",
            "CERTIFICATE": "SERTIFIKAT",
        }

        label_name = label_mapping.get(label_name, label_name)

        print("RAW LABEL:", repr(raw_label))
        print("NORMALIZED LABEL:", repr(label_name))

        # ================= CARI / BUAT LABEL =================
        label_db = db.query(Label).filter(
            func.upper(Label.nama_label) == label_name
        ).first()

        if not label_db:
            label_db = Label(nama_label=label_name)
            db.add(label_db)
            db.flush()

            print(f"[KLASIFIKASI] Label baru dibuat: {label_name}")

        if not label_db or not label_db.id_label:
            raise ValueError(f"Label gagal dibuat/ditemukan: {label_name}")

        # ================= RENAME OTOMATIS =================
        ext = dokumen.nama_file_asli.split(".")[-1].lower()
        tanggal = dokumen.waktu_upload.strftime("%Y%m%d")
        id_pendek = str(dokumen.id)[:8].upper()
        label_bersih = label_name.replace(" ", "_")

        nama_baru = f"{label_bersih}_{id_pendek}_{tanggal}.{ext}"

        # Ini hanya mengubah nama sistem di database.
        # File fisik di MinIO tetap memakai path_minio lama.
        dokumen.nama_file_sistem = nama_baru

        # ================= SIMPAN METADATA OCR AI =================
        existing_meta = db.query(MetadataOCRAI).filter(
            MetadataOCRAI.id_dokumen == dokumen.id
        ).first()

        if existing_meta:
            existing_meta.id_label_prediksi = label_db.id_label
            existing_meta.teks_ocr_raw = teks_hasil[:10000]
            existing_meta.hasil_akurasi = float(confidence)
            existing_meta.is_manually_labeled = False
        else:
            metadata_ai = MetadataOCRAI(
                id_dokumen=dokumen.id,
                id_label_prediksi=label_db.id_label,
                teks_ocr_raw=teks_hasil[:10000],
                hasil_akurasi=float(confidence),
                is_manually_labeled=False
            )
            db.add(metadata_ai)

        dokumen.status_klasifikasi = status_hasil

        db.commit()

        print(
            f"[KLASIFIKASI] SUKSES: "
            f"{dokumen.nama_file_asli} -> {label_name} "
            f"(id_label={label_db.id_label}, confidence={confidence})"
        )

    except Exception as e:
        db.rollback()

        try:
            dokumen = db.query(Dokumen).filter(
                Dokumen.id == dokumen_id
            ).first()

            if dokumen:
                dokumen.status_klasifikasi = "failed"
                db.commit()
        except Exception:
            db.rollback()

        print("ERROR KLASIFIKASI:", str(e))

    finally:
        db.close()
@app.get("/dashboard/recent-documents")
async def get_recent_documents(
    limit: int = 5,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    dokumen_list = (
        db.query(Dokumen)
        .options(
            joinedload(Dokumen.metadata_ai).joinedload(MetadataOCRAI.label_prediksi)
        )
        .filter(
            Dokumen.id_user == current_user.id,
            Dokumen.is_deleted == False
        )
        .order_by(Dokumen.waktu_upload.desc())
        .limit(limit)
        .all()
    )

    return [
        {
            "id": str(d.id),
            "nama_file_asli": d.nama_file_asli,
            "nama_file_sistem": d.nama_file_sistem,
            "status": d.status,
            "status_klasifikasi": d.status_klasifikasi,
            "waktu_upload": d.waktu_upload,
            "hasil_klasifikasi": (
                d.metadata_ai.label_prediksi.nama_label
                if d.metadata_ai and d.metadata_ai.label_prediksi
                else None
            ),
            "confidence": (
                d.metadata_ai.hasil_akurasi
                if d.metadata_ai else None
            ),
        }
        for d in dokumen_list
    ]


# main.py — tambahkan endpoint ini
# @app.get("/dokumen/", response_model=List[DokumenOut])
# async def get_daftar_dokumen(
#     skip: int = 0,
#     limit: int = 10,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     dokumen_list = (
#         db.query(Dokumen)
#         .filter(
#             Dokumen.id_user == current_user.id,
#             Dokumen.is_deleted == False
#         )
#         .order_by(Dokumen.waktu_upload.desc())
#         .offset(skip)
#         .limit(limit)
#         .all()
#     )
#     return dokumen_list

# @app.get("/dokumen/", response_model=List[DokumenOut])
# async def get_daftar_dokumen(
#     skip: int = 0,
#     limit: int = 100,
#     status: Optional[str] = None,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     query = db.query(Dokumen).filter(
#         Dokumen.id_user == current_user.id,
#         Dokumen.is_deleted == False
#     )
#     if status == "pending":
#         # Ambil yang belum dikonfirmasi
#         query = query.filter(
#             Dokumen.status_klasifikasi.notin_(["confirmed", "terkonfirmasi"])
#         )
#     return query.order_by(Dokumen.waktu_upload.desc()).offset(skip).limit(limit).all()

# main.py — hapus response_model, return manual
@app.get("/dokumen/")  # ← hapus response_model
async def get_daftar_dokumen(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = (
        db.query(Dokumen)
        .options(
            joinedload(Dokumen.metadata_ai).joinedload(MetadataOCRAI.label_prediksi),
            joinedload(Dokumen.label_final)
        )
        .filter(
            Dokumen.id_user == current_user.id,
            Dokumen.is_deleted == False
        )
    )
    if status == "pending":
        query = query.filter(
            Dokumen.status_klasifikasi.notin_(["confirmed", "terkonfirmasi"])
        )

    dokumen_list = query.order_by(
        Dokumen.waktu_upload.desc()
    ).offset(skip).limit(limit).all()

    # ← Return manual dengan semua field yang dibutuhkan frontend
    return [
        {
            "id": str(d.id),
            "nama_file_asli": d.nama_file_asli,
            "nama_file_sistem": d.nama_file_sistem,   # nama rename
            "status": d.status,
            "ukuran_byte": d.ukuran_byte,
            "waktu_upload": d.waktu_upload,
            "id_label_final": d.id_label_final,
            "status_klasifikasi": d.status_klasifikasi,
            # ← dari relasi metadata_ai
            "hasil_klasifikasi": (
                d.metadata_ai.label_prediksi.nama_label
                if d.metadata_ai and d.metadata_ai.label_prediksi
                else None
            ),
            "confidence": (
                d.metadata_ai.hasil_akurasi
                if d.metadata_ai else None
            ),
        }
        for d in dokumen_list
    ]

from sqlalchemy import func

@app.get("/dashboard/stats")
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    total_documents = (
        db.query(func.count(Dokumen.id))
        .filter(
            Dokumen.id_user == current_user.id,
            Dokumen.is_deleted == False
        )
        .scalar()
    )

    pending_classification = (
        db.query(func.count(Dokumen.id))
        .filter(
            Dokumen.id_user == current_user.id,
            Dokumen.is_deleted == False,
            Dokumen.status_klasifikasi.in_(["classified", None, ""])
        )
        .scalar()
    )

    storage_used_bytes = current_user.penyimpanan_terpakai_byte or 0

    storage_used_formatted = (
        f"{storage_used_bytes / 1024 / 1024:.2f} MB"
    )

    return {
        "total_documents": total_documents,
        "pending_classification": pending_classification,
        "storage_used_bytes": storage_used_bytes,
        "storage_used_formatted": storage_used_formatted,
    }

@app.get("/dokumen/search")
async def search_dokumen(
    q: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    hasil = (
        db.query(Dokumen)
        .options(
            joinedload(Dokumen.metadata_ai).joinedload(MetadataOCRAI.label_prediksi)
        )
        .filter(
            Dokumen.id_user == current_user.id,
            Dokumen.is_deleted == False,
            or_(
                Dokumen.nama_file_asli.ilike(f"%{q}%"),
                Dokumen.nama_file_sistem.ilike(f"%{q}%"),
                Dokumen.tags.any(Tag.nama_tag.ilike(f"%{q}%")),
                MetadataOCRAI.teks_ocr_raw.ilike(f"%{q}%")
            )
        )
        .outerjoin(MetadataOCRAI)
        .order_by(Dokumen.waktu_upload.desc())
        .all()
    )

    return [
        {
            "id": str(d.id),
            "nama_file_asli": d.nama_file_asli,
            "nama_file_sistem": d.nama_file_sistem,
            "status": d.status,
            "status_klasifikasi": d.status_klasifikasi,
            "waktu_upload": d.waktu_upload,
            "id_label_final": d.id_label_final,
            "hasil_klasifikasi": (
                d.metadata_ai.label_prediksi.nama_label
                if d.metadata_ai and d.metadata_ai.label_prediksi
                else None
            ),
            "confidence": (
                d.metadata_ai.hasil_akurasi
                if d.metadata_ai else None
            ),
        }
        for d in hasil
    ]
# main.py — tambahkan semua ini

# ================== GET DOKUMEN DENGAN FILTER STATUS ==================


# ================== GET DETAIL DOKUMEN ==================
@app.get("/dokumen/{id_dokumen}")
async def get_detail_dokumen(
    id_dokumen: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    dokumen = (
        db.query(Dokumen)
        .options(
            joinedload(Dokumen.metadata_ai).joinedload(MetadataOCRAI.label_prediksi),
            joinedload(Dokumen.label_final),
            joinedload(Dokumen.tags)  
        )
        .filter(
            Dokumen.id == id_dokumen,
            Dokumen.id_user == current_user.id,
            Dokumen.is_deleted == False
        )
        .first()
    )
    if not dokumen:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")

    meta = dokumen.metadata_ai

    return {
        "id": str(dokumen.id),
        "nama_file_asli": dokumen.nama_file_asli,
        "nama_file_sistem": dokumen.nama_file_sistem,
        "status_klasifikasi": dokumen.status_klasifikasi,
        "ukuran_byte": dokumen.ukuran_byte,
        "waktu_upload": dokumen.waktu_upload,
        # Field yang dibutuhkan frontend sidebar
        "kategori": dokumen.label_final.nama_label if dokumen.label_final else (
                    meta.label_prediksi.nama_label if meta and meta.label_prediksi else "-"
                    ),
        "confidence_score": meta.hasil_akurasi if meta else None,
        "confidence": meta.hasil_akurasi if meta else None,        # untuk kompatibilitas
        "hasil_klasifikasi": (meta.label_prediksi.nama_label if meta and meta.label_prediksi else None),
        "teks_ocr": meta.teks_ocr_raw[:500] if meta and meta.teks_ocr_raw else "",
        "tags": [t.nama_tag for t in dokumen.tags],
        # Untuk DokumenOut compatibility
        "id_label_final": dokumen.id_label_final,
    }


# ================== KONFIRMASI DOKUMEN ==================
# ================== KONFIRMASI DOKUMEN ==================
@app.put("/dokumen/{id_dokumen}/konfirmasi")
async def konfirmasi_dokumen(
    id_dokumen: uuid.UUID,
    payload: KonfirmasiPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    dokumen = db.query(Dokumen).filter(
        Dokumen.id == id_dokumen,
        Dokumen.id_user == current_user.id
    ).first()

    if not dokumen:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")

    # ================== AMBIL LABEL PREDIKSI (FALLBACK) ==================
    predicted_label = None
    if dokumen.metadata_ai:
        predicted_label = dokumen.metadata_ai.id_label_prediksi

    # ================== LABEL FINAL ==================
    # PRIORITAS:
    # 1. dari frontend
    # 2. fallback dari AI prediction
    dokumen.id_label_final = payload.id_label_final or predicted_label

    # ================== NAMA FILE ==================
    if payload.nama_file_asli:
        dokumen.nama_file_asli = payload.nama_file_asli

    # ================== STATUS ==================
    dokumen.status_klasifikasi = "confirmed"

    # ================== TAGS (SYNC FULL) ==================
    dokumen.tags.clear()

    for nama_tag in payload.tags:
        tag = db.query(Tag).filter(
            Tag.nama_tag == nama_tag,
            Tag.id_user == current_user.id
        ).first()

        if not tag:
            tag = Tag(nama_tag=nama_tag, id_user=current_user.id)
            db.add(tag)
            db.flush()

        dokumen.tags.append(tag)

    db.commit()
    db.refresh(dokumen)

    # ================== DEBUG ==================
    print("PAYLOAD:", payload.dict())
    print("PREDICTED LABEL:", predicted_label)
    print("FINAL LABEL:", dokumen.id_label_final)

    # ================== RESPONSE ==================
    return {
        "message": "Dokumen berhasil dikonfirmasi",
        "id_label_final": dokumen.id_label_final
    }

@app.route('/dokumen/view/<int:id>')
def view_pdf(id):
    file = get_file_from_db(id)  # ambil path file

    return send_file(
        file.path,
        mimetype='application/pdf'
    )
# ----------------------------------------------------------------- LAMA ----------------------------------------------------------------- 
# from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, status
# from sqlalchemy import create_engine, text
# from sqlalchemy.orm import Session, sessionmaker, joinedload
# from minio import Minio
# from minio.error import S3Error
# from models import Dokumen
# from database import engine, Base, SessionLocal
# import models
# import os
# import io
# import uuid
# from fastapi.responses import StreamingResponse
# from fastapi.middleware.cors import CORSMiddleware
# from minio.error import S3Error
# from pydantic import BaseModel, EmailStr, Field
# from passlib.context import CryptContext
# from datetime import datetime, timedelta
# from jose import jwt
# import smtplib
# from email.mime.text import MIMEText
# from email.mime.multipart import MIMEMultipart
# from fastapi import BackgroundTasks
# from fastapi.security import OAuth2PasswordBearer
# # Cari bagian ini di main.py dan lengkapi:
# from models import User, Dokumen, PaketLangganan, KategoriMaster, MetadataAI, Tag, RoleEnum, StatusAkunEnum
# from typing import List
# from sqlalchemy import or_
# from minio.sse import SseS3
# from fastapi import BackgroundTasks
# import fitz  # PyMuPDF
# import pytesseract
# from PIL import Image
# import io
# import joblib
# import re
# from minio.commonconfig import CopySource
# from dotenv import load_dotenv




# def get_password_hash(password):
#     return pwd_context.hash(password)

# def verify_password(plain_password, hashed_password):
#     return pwd_context.verify(plain_password, hashed_password)

# def create_access_token(data: dict, expires_delta: timedelta = None):
#     to_encode = data.copy()
#     if expires_delta:
#         expire = datetime.utcnow() + expires_delta
#     else:
#         expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
#     to_encode.update({"exp": expire})
#     return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# def proses_ekstraksi_dokumen(dokumen_id: str, db: Session):
#     metadata = db.query(MetadataAI).filter(MetadataAI.id_dokumen == dokumen_id).first()
#     dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id).first()
    
#     if not metadata or not dokumen: return
        
#     metadata.status_klasifikasi = "Diproses (Processing)"
#     db.commit()
    
#     try:
#         response = minio_client.get_object(BUCKET_NAME, dokumen.minio_object_name)
#         file_bytes = response.read()
#         response.close()
#         response.release_conn()
        
#         teks_hasil = ""
#         # Extraction Logic
#         if "pdf" in dokumen.tipe_file.lower() or dokumen.nama_file_asli.lower().endswith('.pdf'):
#             pdf_doc = fitz.open(stream=file_bytes, filetype="pdf")
#             for page in pdf_doc:
#                 teks_hasil += page.get_text()
                
#             if len(teks_hasil.strip()) < 20:
#                 teks_hasil = ""
#                 for page in pdf_doc:
#                     pix = page.get_pixmap()
#                     img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
#                     teks_hasil += pytesseract.image_to_string(img)
#         else:
#             img = Image.open(io.BytesIO(file_bytes))
#             teks_hasil = pytesseract.image_to_string(img)
            
#         teks_hasil = teks_hasil.strip()
        
#         # --- PERBAIKAN 1: Inisialisasi Variabel Default ---
#         # Beri nilai bawaan agar jika AI gagal, tidak terjadi NameError
#         status_dokumen = "Gagal: Teks kosong/Model Error"
#         skor_maksimal = 0.0
#         id_kategori = None
#         nama_sistem_baru = dokumen.minio_object_name # Jangan ubah nama file jika gagal
        
#         # 3. Proses Prediksi SVM (Tahap 5)
#         if svm_model and teks_hasil:
#             teks_bersih = bersihkan_teks(teks_hasil)
#             prediksi_kategori = svm_model.predict([teks_bersih])[0]
#             skor_maksimal = max(svm_model.predict_proba([teks_bersih])[0])
            
#             status_dokumen = "Terklasifikasi (Classified)" if skor_maksimal >= 0.80 else "Perlu Tinjauan (Needs Review)"
            
#             kat_db = db.query(KategoriMaster).filter(KategoriMaster.nama_kategori.ilike(f"%{prediksi_kategori}%")).first()
#             if not kat_db:
#                 kat_db = KategoriMaster(nama_kategori=prediksi_kategori)
#                 db.add(kat_db)
#                 db.flush()
#             id_kategori = kat_db.id_kategori

#             # 4. Auto-Rename File Fisik di MinIO
#             now = datetime.now()
#             ext = dokumen.tipe_file.split('/')[-1] if '/' in dokumen.tipe_file else 'pdf'
#             nama_sistem_baru = f"{now.year}_{now.month:02}_SMT-X_{prediksi_kategori}_{dokumen.id[:6]}.{ext}".replace(" ", "_")
            
#             minio_client.copy_object(BUCKET_NAME, nama_sistem_baru, CopySource(BUCKET_NAME, dokumen.minio_object_name))
#             minio_client.remove_object(BUCKET_NAME, dokumen.minio_object_name)
            
#         # 5. Simpan Seluruh Perubahan ke PostgreSQL
#         dokumen.minio_object_name = nama_sistem_baru
#         dokumen.nama_file_sistem = nama_sistem_baru
#         dokumen.id_kategori_svm = id_kategori
        
#         metadata.teks_ocr = teks_hasil
#         metadata.confidence_score = float(skor_maksimal)
#         metadata.status_klasifikasi = status_dokumen
        
#         db.commit()
#         print(f"âœ… Sukses Ekstraksi & Klasifikasi: {dokumen_id}")
            
#     except Exception as e:
#         db.rollback()
        
#         # --- PERBAIKAN 2: Pemotongan Karakter ---
#         # Potong string maksimal 50 karakter agar tidak ditolak PostgreSQL
#         pesan_error = f"Error: {str(e)}"
#         metadata.status_klasifikasi = pesan_error[:50] 
        
#         db.commit()
#         print(f"âŒ Error Pipeline pada {dokumen_id}: {e}")



# @app.post("/upload/")
# async def upload_dokumen(
#     background_tasks: BackgroundTasks, # <--- 1. TAMBAHKAN INI
#     files: List[UploadFile] = File(...), 
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     hasil_upload = []
    
#     # Cek Kuota Maksimal User (Tahap 1)
#     paket = db.query(PaketLangganan).filter(PaketLangganan.id_paket == current_user.id_paket).first()
#     if paket and current_user.kuota_terpakai_byte >= paket.max_kuota_byte:
#         raise HTTPException(status_code=403, detail="Kuota penyimpanan penuh. Tidak dapat mengunggah file baru.")

#     for file in files:
#         # Validasi Ekstensi (Tahap 2)
#         ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
#         if ext not in ALLOWED_EXTENSIONS:
#             raise HTTPException(status_code=400, detail=f"Ekstensi {ext} tidak diizinkan. Hanya PDF, DOCX, JPG, PNG.")
        
#         file_content = await file.read()
#         file_size = len(file_content)
        
#         # Validasi Ukuran (Tahap 2)
#         if file_size > MAX_FILE_SIZE:
#             raise HTTPException(status_code=400, detail=f"File {file.filename} melebihi batas 5 MB.")
            
#         try:
#             unik_id = str(uuid.uuid4())
#             now = datetime.now()
            
#             # Auto-Rename Sementara sebelum AI berjalan (Tahap 4)
#             minio_name = f"{now.year}_{now.month:02}_SMT-X_Unclassified_{unik_id[:6]}.{ext}"
            
#             # 1. Upload ke MinIO
#             minio_client.put_object(
#                 BUCKET_NAME, minio_name, io.BytesIO(file_content), file_size, content_type=file.content_type
#             )
            
#             # 2. Simpan Metadata Dokumen
#             db_dokumen = Dokumen(
#                 id=unik_id,
#                 uploader_id=current_user.id,
#                 nama_file_asli=file.filename,
#                 nama_file_sistem=minio_name,
#                 minio_object_name=minio_name,
#                 tipe_file=file.content_type,
#                 ukuran_byte=file_size
#             )
#             db.add(db_dokumen)
            
#             # 3. Antrean Metadata AI (Status 1: Menunggu)
#             db_metadata = MetadataAI(id_dokumen=unik_id, status_klasifikasi="Menunggu (Queued)")
#             db.add(db_metadata)
            
#             # 4. Update Kuota Terpakai
#             current_user.kuota_terpakai_byte += file_size
            
#             # 5. COMMIT KE DATABASE PER FILE
#             db.commit() # <--- 2. PINDAHKAN KE SINI
            
#             hasil_upload.append({"nama_file": file.filename, "id_dokumen": unik_id, "status": "Queued"})
            
#             # 6. JALANKAN AI DI LATAR BELAKANG
#             # AI (PyMuPDF, Tesseract, SVM) akan memproses file ini secara asinkron
#             background_tasks.add_task(proses_ekstraksi_dokumen, unik_id, db) # <--- 3. TAMBAHKAN INI
            
#         except Exception as e:
#             db.rollback()
#             raise HTTPException(status_code=500, detail=f"Gagal memproses {file.filename}: {e}")
            
#     # db.commit() <--- HAPUS ATAU KOMENTARI YANG LAMA INI
#     return {"pesan": f"{len(hasil_upload)} dokumen berhasil diarsip", "detail": hasil_upload}

# # 1. LIHAT SEMUA DOKUMEN (Direktori)
# @app.get("/dokumen/")
# def get_semua_dokumen(
#     tab: str = None, 
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     # Gunakan joinedload agar data relasi langsung terkirim dalam 1 kueri ke frontend
#     query = db.query(Dokumen).options(
#         joinedload(Dokumen.metadata_ai),
#         joinedload(Dokumen.kategori)
#     ).filter(
#         Dokumen.uploader_id == current_user.id,
#         Dokumen.is_deleted == False
#     )
    
#     # Logika Filter Metode PARA (Tahap 6)
#     if tab == "projects":
#         query = query.filter(Dokumen.tags.any(Tag.nama_tag.in_(["Semester Aktif", "Urgent"])))
#     elif tab == "areas":
#         query = query.outerjoin(KategoriMaster).filter(
#             or_(
#                 KategoriMaster.nama_kategori.in_(["Sertifikat", "Transkrip"]),
#                 Dokumen.tags.any(Tag.nama_tag.in_(["SKEK", "Yudisium"]))
#             )
#         )
#     elif tab == "resources":
#         query = query.outerjoin(KategoriMaster).filter(
#             or_(
#                 KategoriMaster.nama_kategori == "Pedoman",
#                 Dokumen.tags.any(Tag.nama_tag == "Referensi")
#             )
#         )
#     elif tab == "archives":
#         query = query.filter(Dokumen.tags.any(Tag.nama_tag == "Riwayat Semester Lalu"))

#     return query.order_by(Dokumen.waktu_upload.desc()).all()

# @app.get("/dokumen/antrean/")
# def get_antrean_dokumen(
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     """
#     Mengambil daftar dokumen milik user yang BELUM dikonfirmasi.
#     Dokumen dengan status 'Terkonfirmasi' atau 'Confirmed' akan disembunyikan.
#     """
#     dokumen_list = db.query(Dokumen).outerjoin(MetadataAI).filter(
#         Dokumen.uploader_id == current_user.id,
#         Dokumen.is_deleted == False,
#         ~MetadataAI.status_klasifikasi.ilike("%Terkonfirmasi%"), # Abaikan yang Terkonfirmasi
#         ~MetadataAI.status_klasifikasi.ilike("%Confirmed%")      # Abaikan yang Confirmed
#     ).order_by(Dokumen.waktu_upload.desc()).all()
    
#     return dokumen_list

# # 2. LIHAT DETAIL 1 DOKUMEN
# @app.get("/dokumen/{dokumen_id}")
# def get_detail_dokumen(
#     dokumen_id: str, 
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     dokumen = db.query(Dokumen).filter(
#         Dokumen.id == dokumen_id,
#         Dokumen.uploader_id == current_user.id,
#         Dokumen.is_deleted == False
#     ).first()
    
#     if not dokumen:
#         raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")
        
#     # Ambil data relasi dengan aman
#     kategori_nama = dokumen.kategori.nama_kategori if dokumen.kategori else "-"
#     status_ai = dokumen.metadata_ai.status_klasifikasi if dokumen.metadata_ai else "Unknown"
#     skor_ai = dokumen.metadata_ai.confidence_score if dokumen.metadata_ai else 0.0
    
#     return {
#         "id": dokumen.id,
#         "nama_file_asli": dokumen.nama_file_asli,
#         "kategori": kategori_nama,
#         "status_klasifikasi": status_ai,
#         "confidence_score": skor_ai,
#         "tags": [tag.nama_tag for tag in dokumen.tags]
#     }

# # 3. DOWNLOAD FILE DARI MINIO
from fastapi.responses import StreamingResponse

@app.get("/download/{dokumen_id}")
def download_dokumen(
    dokumen_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    dokumen = db.query(Dokumen).filter(
        Dokumen.id == dokumen_id,
        Dokumen.id_user == current_user.id,
        Dokumen.is_deleted == False
    ).first()

    if not dokumen:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")

    if not dokumen.path_minio:
        raise HTTPException(status_code=400, detail="File tidak punya path MinIO")

    try:
        file_stream = minio_client.get_object(
            "arsip-dokumen",
            dokumen.path_minio
        )

        def iterfile():
            for chunk in file_stream.stream(32 * 1024):
                yield chunk
            file_stream.close()
            file_stream.release_conn()

        return StreamingResponse(
            iterfile(),
            media_type=dokumen.tipe_file or "application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{dokumen.nama_file_asli}"'
            }
        )

    except Exception as e:
        print("MINIO ERROR:", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/dokumen/{id_dokumen}")
async def delete_dokumen(
    id_dokumen: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    dokumen = db.query(Dokumen).filter(
        Dokumen.id == id_dokumen,
        Dokumen.id_user == current_user.id
    ).first()

    if not dokumen:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")

    # =========================
    # HAPUS FILE DI MINIO
    # =========================
    try:
        minio_client.remove_object(
            "arsip-dokumen",
            dokumen.path_minio  # ini nama file di minio (BUKAN nama asli)
        )
    except Exception as e:
        print("MinIO delete error:", e)

    # =========================
    # HAPUS DB
    # =========================
    db.delete(dokumen)
    db.commit()

    return {"message": "Dokumen berhasil dihapus"}


from fastapi import Request

from fastapi import Request

@app.put("/dokumen/{id}")
async def update_dokumen(
    id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    data = await request.json()

    print("🔥 UPDATE HIT")

    dokumen = db.query(Dokumen).filter(
        Dokumen.id == id,
        Dokumen.id_user == current_user.id
    ).first()

    if not dokumen:
        raise HTTPException(status_code=404, detail="Not found")

    dokumen.nama_file_asli = data.get("nama_file_asli")
    dokumen.id_label_final = data.get("id_label_final")

    db.commit()
    db.refresh(dokumen)

    return {"message": "success"}
# # ==========================================
# # ENDPOINT LUPA PASSWORD & RESET
# # ==========================================

# @app.post("/forgot-password")
# async def forgot_password(
#     request: ForgotPasswordRequest, 
#     background_tasks: BackgroundTasks, 
#     db: Session = Depends(get_db) # Tambahkan dependency database
# ):
#     # 1. Cek apakah email ada di database PostgreSQL
#     user = db.query(User).filter(User.email == request.email).first()
    
#     # Untuk keamanan, kita tetap mengembalikan pesan sukses meskipun email tidak ditemukan
#     # Ini untuk mencegah "email enumeration" (agar orang jahat tidak tahu email mana yang terdaftar)
#     if not user:
#         return {"message": "Jika email terdaftar, tautan reset telah dikirim."}
    
#     # 2. Buat Token Reset 
#     # Kita tambahkan klaim "type": "reset" agar token login biasa tidak bisa dipakai untuk reset password
#     # Dan pastikan token ini punya masa berlaku singkat (misal 15 menit)
#     reset_token_data = {
#         "sub": user.email, 
#         "type": "reset"
#     }
    
#     # Anda bisa memodifikasi fungsi create_access_token agar menerima parameter expire tambahan,
#     # atau biarkan default jika sudah cukup aman.


#     reset_token = create_access_token(
#     data={"sub": user.email, "type": "reset"},
#     expires_delta=timedelta(minutes=15) # Token hanya aktif 15 menit
# )
    
#     # 3. Kirim email di background
#     # Fungsi send_reset_email yang Anda buat di atas sudah benar
#     background_tasks.add_task(send_reset_email, user.email, reset_token)
    
#     return {"message": "Jika email terdaftar, tautan reset telah dikirim."}


# @app.post("/reset-password")
# async def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
#     try:
#         # 1. Decode token
#         payload = jwt.decode(request.token, SECRET_KEY, algorithms=[ALGORITHM])
#         email: str = payload.get("sub")
#         token_type: str = payload.get("type")
        
#         # 2. Validasi token
#         if email is None or token_type != "reset":
#             raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token tidak valid")
            
#         # 3. Cari user di PostgreSQL (Bukan users_db)
#         user = db.query(User).filter(User.email == email).first()
#         if not user:
#             raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User tidak ditemukan")
            
#         # 4. Update password dengan Argon2
#         user.hashed_password = get_password_hash(request.new_password)
        
#         # 5. Simpan perubahan
#         db.commit()
        
#         return {"message": "Password berhasil diubah. Silakan login."}
        
#     except jwt.ExpiredSignatureError:
#         raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token sudah kedaluwarsa")
#     except jwt.JWTError:
#         raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token tidak valid")    

# @app.get("/users/me")
# async def read_users_me(current_user: User = Depends(get_current_user)):
#     return {
#         "id": current_user.id,
#         "full_name": current_user.full_name,
#         "email": current_user.email
#     }


# # --- Pydantic Schema untuk AI ---
# class AIUpdate(BaseModel):
#     teks_ocr: str
#     confidence_score: float
#     id_kategori_svm: int # ID dari KategoriMaster
#     status_klasifikasi: str = "completed"

# # 1. DELETE DOKUMEN (Soft Delete)
# @app.delete("/dokumen/{dokumen_id}")
# def soft_delete_dokumen(dokumen_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
#     dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id, Dokumen.uploader_id == current_user.id).first()
#     if not dokumen:
#         raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")
    
#     dokumen.is_deleted = True
#     dokumen.deleted_at = datetime.now(timezone.utc)
#     db.commit()
#     return {"message": "Dokumen dipindahkan ke tempat sampah"}

# # 2. UPDATE HASIL AI (Biasanya dipanggil oleh Worker SVM)
# @app.put("/dokumen/{dokumen_id}/ai-result")
# def update_ai_result(dokumen_id: str, data: AIUpdate, db: Session = Depends(get_db)):
#     # Update Metadata AI
#     metadata = db.query(MetadataAI).filter(MetadataAI.id_dokumen == dokumen_id).first()
#     if not metadata:
#         raise HTTPException(status_code=404, detail="Metadata AI tidak ditemukan")
    
#     metadata.teks_ocr = data.teks_ocr
#     metadata.confidence_score = data.confidence_score
#     metadata.status_klasifikasi = data.status_klasifikasi
    
#     # Update kategori di tabel Dokumen
#     dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id).first()
#     dokumen.id_kategori_svm = data.id_kategori_svm
    
#     db.commit()
#     return {"message": "Hasil klasifikasi AI berhasil diperbarui"}


# # --- Pydantic Schemas ---
# class TagCreate(BaseModel):
#     nama_tag: str

# # 1. GET SEMUA KATEGORI MASTER
# @app.get("/kategori/")
# def get_categories(db: Session = Depends(get_db)):
#     return db.query(KategoriMaster).all()

# # 2. POST BUAT TAG BARU
# @app.post("/tags/")
# def create_tag(tag: TagCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
#     new_tag = Tag(nama_tag=tag.nama_tag, pembuat_id=current_user.id)
#     db.add(new_tag)
#     db.commit()
#     db.refresh(new_tag)
#     return new_tag

# # 3. POST SEMATKAN TAG KE DOKUMEN
# @app.post("/dokumen/{dokumen_id}/tags")
# def attach_tag_to_doc(dokumen_id: str, tag_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
#     dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id, Dokumen.uploader_id == current_user.id).first()
#     tag = db.query(Tag).filter(Tag.id_tag == tag_id).first()
    
#     if not dokumen or not tag:
#         raise HTTPException(status_code=404, detail="Dokumen atau Tag tidak ditemukan")
    
#     dokumen.tags.append(tag)
#     db.commit()
#     return {"message": f"Tag {tag.nama_tag} berhasil disematkan"}


# @app.get("/users/me/stats")
# def get_user_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
#     # 1. Hitung Total Dokumen (Bukan yang di hapus)
#     total_docs = db.query(func.count(Dokumen.id)).filter(
#         Dokumen.uploader_id == current_user.id, 
#         Dokumen.is_deleted == False
#     ).scalar()
    
#     # 2. Hitung Penggunaan Kuota (dalam MB agar mudah dibaca UI)
#     total_bytes = db.query(func.sum(Dokumen.ukuran_byte)).filter(
#         Dokumen.uploader_id == current_user.id,
#         Dokumen.is_deleted == False
#     ).scalar() or 0
    
#     # 3. Hitung Dokumen per Kategori
#     docs_per_category = db.query(
#         KategoriMaster.nama_kategori, 
#         func.count(Dokumen.id)
#     ).join(Dokumen).filter(
#         Dokumen.uploader_id == current_user.id,
#         Dokumen.is_deleted == False
#     ).group_by(KategoriMaster.nama_kategori).all()
    
#     return {
#         "user": current_user.full_name,
#         "total_dokumen": total_docs,
#         "kuota_terpakai_mb": round(total_bytes / (1024 * 1024), 2),
#         "statistik_kategori": {cat: count for cat, count in docs_per_category}
#     }


# @app.put("/dokumen/{dokumen_id}/ai-result")
# def update_ai_result(dokumen_id: str, data: AIUpdate, db: Session = Depends(get_db)):
#     metadata = db.query(MetadataAI).filter(MetadataAI.id_dokumen == dokumen_id).first()
#     dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id).first()
    
#     if not metadata or not dokumen:
#         raise HTTPException(status_code=404, detail="Data tidak ditemukan")
    
#     # Evaluasi Skor AI (Tahap 5)
#     if data.confidence_score >= 0.80:
#         status_baru = "Terklasifikasi (Classified)"
#     else:
#         status_baru = "Perlu Tinjauan (Needs Review)"
        
#     metadata.teks_ocr = data.teks_ocr
#     metadata.confidence_score = data.confidence_score
#     metadata.status_klasifikasi = status_baru
#     dokumen.id_kategori_svm = data.id_kategori_svm
    
#     # Opsional: Lakukan Rename Ulang file sistem jika Kategori sudah ditemukan di sini
#     db.commit()
#     return {"message": "Hasil klasifikasi AI berhasil diperbarui", "status": status_baru}


# @app.get("/search/")
# def search_dokumen(
#     q: str, 
#     db: Session = Depends(get_db), 
#     current_user: User = Depends(get_current_user)
# ):
#     ts_query = func.plainto_tsquery('indonesian', q)

#     hasil = db.query(Dokumen).outerjoin(MetadataAI).filter(
#         Dokumen.uploader_id == current_user.id,
#         Dokumen.is_deleted == False,
#         or_(
#             Dokumen.nama_file_asli.ilike(f"%{q}%"),
#             Dokumen.tags.any(Tag.nama_tag.ilike(f"%{q}%")),
#             # Baris di bawah ini yang dicocokkan dengan Expression Index
#             func.to_tsvector('indonesian', MetadataAI.teks_ocr).op('@@')(ts_query)
#         )
#     ).all()
    
#     return hasil

# @app.put("/dokumen/{dokumen_id}/konfirmasi")
# def konfirmasi_dokumen_manual(
#     dokumen_id: str, 
#     data: KonfirmasiDokumen, 
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user)
# ):
#     dokumen = db.query(Dokumen).filter(Dokumen.id == dokumen_id, Dokumen.uploader_id == current_user.id).first()
#     metadata = db.query(MetadataAI).filter(MetadataAI.id_dokumen == dokumen_id).first()
    
#     if not dokumen or not metadata:
#         raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan")
        
#     # 1. Update Metadata Utama
#     dokumen.nama_file_asli = data.nama_file_asli
#     metadata.status_klasifikasi = data.status_klasifikasi
    
#     # 2. LOGIKA PENYIMPANAN TAGS KE PIVOT TABLE
#     dokumen.tags.clear() # Bersihkan tag lama agar sinkron jika ada yang dihapus di UI
    
#     for tag_name in data.tags:
#         tag_name = tag_name.lower().strip()
#         # Cek apakah tag sudah pernah dibuat di database
#         tag_db = db.query(Tag).filter(Tag.nama_tag == tag_name).first()
#         if not tag_db:
#             # Jika belum ada, buat Tag baru
#             tag_db = Tag(nama_tag=tag_name, pembuat_id=current_user.id)
#             db.add(tag_db)
#             db.flush() # Dapatkan ID Tag tanpa di-commit
        
#         # Sematkan tag tersebut ke dokumen ini (Mengisi tabel dokumen_tags otomatis!)
#         dokumen.tags.append(tag_db)
    
#     db.commit()
#     return {"message": "Metadata & Tags berhasil dikonfirmasi dan disimpan."}


# @app.get("/tags/")
# def get_all_tags(db: Session = Depends(get_db)):
#     # Mengambil tag unik untuk sugesti di UI
#     return db.query(Tag).all()


