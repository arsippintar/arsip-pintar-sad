from database import engine, Base
import models  # Wajib di-import agar SQLAlchemy membaca struktur baru

print("Membongkar seluruh tabel lama...")
Base.metadata.drop_all(bind=engine)

print("Merakit ulang tabel dengan struktur baru...")
Base.metadata.create_all(bind=engine)

print("âœ… SUKSES: Database berhasil di-reset ke versi terbaru!")