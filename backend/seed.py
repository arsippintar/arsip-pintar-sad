from database import SessionLocal
from models import PaketLangganan, KategoriMaster

def seed_data():
    db = SessionLocal()
    try:
        # 1. Seed Paket Langganan (Wajib ada ID 1 untuk Register)
        if not db.query(PaketLangganan).first():
            print("Mengisi data paket langganan...")
            paket_list = [
                PaketLangganan(id_paket=1, nama_paket="Gratis", max_kuota_byte=104857600, harga_bulanan=0), # 100MB
                PaketLangganan(id_paket=2, nama_paket="Pro", max_kuota_byte=1073741824, harga_bulanan=50000), # 1GB
            ]
            db.add_all(paket_list)

        # 2. Seed Kategori Master (Untuk Klasifikasi SVM)
        if not db.query(KategoriMaster).first():
            print("Mengisi data kategori master...")
            kategori_list = [
                KategoriMaster(nama_kategori="KRS"),
                KategoriMaster(nama_kategori="KHS"),
                KategoriMaster(nama_kategori="Transkrip Nilai"),
                KategoriMaster(nama_kategori="Pedoman"),
                KategoriMaster(nama_kategori="Lain-lain")
            ]
            db.add_all(kategori_list)

        db.commit()
        print("âœ… SEEDING SELESAI: Data awal berhasil dimasukkan!")
    except Exception as e:
        print(f"âŒ GAGAL SEEDING: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()