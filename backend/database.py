# // backend/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Sesuaikan dengan URL yang sudah berhasil di main.py
DB_URL = "postgresql+psycopg://admin_sad:password_db@10.0.2.129:2432/arsip_db"

engine = create_engine(DB_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass