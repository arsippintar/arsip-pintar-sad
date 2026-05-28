from database import SessionLocal
from models import Label


def seed_data():
    db = SessionLocal()

    try:
        labels = [
            "KHS",
            "KRS",
            "SERTIFIKAT",
            "TRANSKRIP",
        ]

        print("Mengisi data labels...")

        for nama_label in labels:
            existing_label = db.query(Label).filter(
                Label.nama_label == nama_label
            ).first()

            if not existing_label:
                db.add(Label(nama_label=nama_label))
                print(f"  + {nama_label}")
            else:
                print(f"  - {nama_label} sudah ada")

        db.commit()
        print("SEEDING SELESAI: Data label berhasil dimasukkan!")

    except Exception as e:
        db.rollback()
        print(f"GAGAL SEEDING: {e}")

    finally:
        db.close()


if __name__ == "__main__":
    seed_data()