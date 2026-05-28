from sqlalchemy import text
from database import engine, Base
import models  # wajib agar semua model terbaca SQLAlchemy


def reset_database():
    print("Menghapus seluruh schema public...")
    
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
        conn.execute(text("GRANT ALL ON SCHEMA public TO public"))

    print("Semua tabel lama berhasil dihapus.")

    print("Merakit ulang tabel dari models.py...")
    Base.metadata.create_all(bind=engine)

    print("SUKSES: Database berhasil di-reset ke struktur terbaru!")


if __name__ == "__main__":
    reset_database()