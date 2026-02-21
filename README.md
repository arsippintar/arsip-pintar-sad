```markdown
# 📂 Sistem Klasifikasi & Pengarsipan Dokumen Digital (SAD22)

Proyek Sistem Analisis dan Desain (SAD) untuk otomatisasi pengarsipan dokumen digital menggunakan Machine Learning (SVM) dan penyimpanan berbasis S3.

---

## 🛠 Tech Stack

### Frontend (Area Kerja: Aulia)
* **Framework:** Vue.js 3 (SFC)
* **Language:** TypeScript
* **State Management:** Pinia
* **Routing:** Vue Router (SPA Development)
* **Tools:** Vite, ESLint (Linter), Prettier (Formatter)

### Backend (Area Kerja: Ismi & Umar)
* **Framework:** FastAPI (Python)
* **Database:** PostgreSQL (Metadata Storage)
* **Object Storage:** MinIO via NFS Mount (`/mnt/staging_sad22`)
* **ML Model:** Scikit-Learn (SVM / Naive Bayes)

---

## 📁 Struktur Proyek

```text
arsip-sad-app/
├── frontend/               # Vue.js + TypeScript Application
│   ├── src/                # Source code utama
│   ├── Dockerfile          # Script build Vue ke Nginx
│   ├── package.json        # Dependensi & Scripts
│   └── vite.config.ts      # Konfigurasi Vite
├── backend/                # FastAPI Application
│   ├── app/                # Router, DB Connection, & S3 Logic
│   ├── main.py             # Entry point API
│   ├── requirements.txt    # Library Python
│   └── Dockerfile          # Script build Python/FastAPI
├── ml_model/               # Machine Learning Research
│   ├── model_svm.joblib    # Binary model hasil training
│   └── train.py            # Script training/retraining
├── docker-compose.yml      # Orchestration untuk Deployment Staging
├── .gitignore              # Ignored files (node_modules, .env, dll)
└── README.md               # Dokumentasi Proyek

```

---

## 🚀 Panduan Pengembangan

### 1. Frontend Lokal

Pastikan Node.js v18+ terinstal.

```bash
cd frontend
npm install
npm run dev

```

### 2. Backend & ML Lokal

Pastikan Python 3.10+ dan virtual environment aktif.

```bash
cd backend
pip install -r requirements.txt
python main.py

```

---

## 🌐 Koneksi Staging (Server Ubuntu via Tailscale)

Layanan yang berjalan di server staging:

* **API Staging:** `http://10.0.2.129:2000`
* **PostgreSQL:** `10.0.2.129:2432`
* **MinIO Console:** `http://10.0.2.129:2001`
* **NFS Mount Path:** `/mnt/staging_sad22` (Dataset fisik)

---

## 🌿 Aturan Branching & Kolaborasi

Kita menggunakan sistem *Developer Branching*. Hindari melakukan `push` langsung ke branch `main`.

**Daftar Branch Utama:**
* `main` : Kode final yang sudah stabil dan berjalan di server.
* `dev-umar` : Area kerja individual Umar (untuk 2 fitur ML/Backend).
* `dev-aulia` : Area kerja individual Aulia (untuk 2 fitur Frontend).
* `dev-ismi` : Area kerja individual Ismi (untuk 2 fitur Backend/Database).
* `feat-shared` : Branch khusus untuk 1 fitur kolaborasi yang dikerjakan bersama.

**Alur Kerja (Workflow):**
1. Selalu pastikan branch Anda *up-to-date* dengan main: `git pull origin main`
2. Pindah ke branch masing-masing: `git checkout dev-[nama]`
3. Lakukan *commit* dan *push* pekerjaan individual di branch tersebut.
4. Untuk fitur kolaborasi, pindah dan kerjakan bersama di: `git checkout feat-shared`
5. Setelah fitur selesai dan dites, buat **Pull Request (PR)** ke `main` untuk digabungkan.

**Catatan:** Jangan langsung *push* ke `main`. Lakukan Pull Request (PR) dan pastikan Linter (ESLint) tidak ada error sebelum merge.

---

## 👥 Tim Pengembang

* **Umar Abdul Aziz**
* **Aulia Fatiha Sari**
* **Ismi Laura**

``

---

### Perubahan Utama:
1.  **Detail Frontend:** Saya menambahkan informasi **TypeScript, Pinia, dan Vue Router** di bagian Tech Stack.
2.  **Struktur Folder:** Folder `src/` di frontend dan `app/` di backend telah disesuaikan dengan skema Anda.
3.  **Deployment Ready:** Menambahkan informasi `docker-compose.yml` sebagai pusat konfigurasi di server Ubuntu.
4.  **NFS Context:** Menambahkan path `/mnt/staging_sad22` di bagian koneksi server agar tim tahu di mana file fisik disimpan.

Apakah Anda ingin saya bantu membuat isi file `.gitignore` agar file model yang besar atau folder `node_modules` tidak mengotori repository Git Anda?

```