from http.client import responses
import os
import io
import uuid
import re
import joblib
import smtplib
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import fitz
import pytesseract
from PIL import Image
from dotenv import load_dotenv
from jose import jwt
from passlib.context import CryptContext
from minio import Minio
from minio.commonconfig import CopySource
from sqlalchemy import create_engine, text, or_, func
from sqlalchemy.orm import Session, joinedload
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, status, BackgroundTasks, Response, Request, Cookie
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import StreamingResponse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import models
from database import engine, SessionLocal, Base
from models import (
    User, Label, Dokumen, MetadataOCRAI, Tag
)

from schemas import (
    UserBase, UserLogin, UserRegister, UserOut, UserMeResponse, Token, TokenPayload,KonfirmasiPayload, 
    ForgotPasswordRequest, ResetPasswordRequest,
    DokumenOut,
)

import io
import uuid

from fastapi import BackgroundTasks
from database import SessionLocal
from ml_model.classifier import classify_text

from ml_model.pdf_extractor import (
    extract_text_from_pdf_bytes
)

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

# DB_URL = "postgresql+psycopg://admin_sad:password_db@100.100.30.51:2432/arsip_db"
DB_URL = os.getenv(
    "DB_URL"
) or f"postgresql+psycopg://{os.getenv('DB_USER')}:" \
   f"{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:" \
   f"{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"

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
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Email sudah terdaftar")
    
    new_user = User(
        email=user_data.email,
        full_name=user_data.full_name, 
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
    user = db.query(User).filter(User.email == credentials.email).first()
    
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email atau password salah")
    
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
    current_user.refresh_token = None
    db.commit()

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
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        
        if not user_id or payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        user = db.query(User).filter(User.id == user_id).first()
        if not user or user.refresh_token != refresh_token:
            raise HTTPException(status_code=401, detail="Refresh token revoked or mismatch")

        new_access_token = create_access_token(data={"sub": str(user.id)})

        return {"access_token": new_access_token, "token_type": "bearer"}

    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Refresh token expired")

@app.get("/users/me", response_model=UserMeResponse)
async def get_my_profile(current_user: User = Depends(get_current_user)):

    return current_user

@app.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == request.email).first()
    
    if user:
        hash_fragment = user.password_hash[-10:]

        token = create_access_token(
            data={"sub": str(user.id), "type": "reset", "ph": hash_fragment}, 
            expires_delta=timedelta(minutes=15)
        )

        print(f"\nDEBUG RESET TOKEN: {token}\n")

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

            # validasi ekstensi
            if ext not in ALLOWED_EXTENSIONS:
                hasil.append({
                    "file": file.filename,
                    "status": "failed",
                    "error": "Format tidak didukung"
                })
                continue

            # validasi ukuran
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

            # cleanup MinIO kalau DB gagal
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

@app.put("/dokumen/{id}")
async def update_dokumen(
    id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    data = await request.json()

    print("UPDATE HIT")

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