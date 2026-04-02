# /backend/Dockerfile
# Gunakan image Python yang ringan
FROM python:3.11-slim

WORKDIR /app

# Mencegah Python menulis file .pyc ke disk
ENV PYTHONDONTWRITEBYTECODE 1
# Menjaga agar log langsung tampil di terminal (tidak di-buffer)
ENV PYTHONUNBUFFERED 1

# Install dependencies sistem yang mungkin dibutuhkan library Python (misal psycopg2)
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy dan install requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy seluruh kode backend
COPY . .

# Expose port untuk FastAPI (misal 8000)
EXPOSE 8000

# Jalankan server uvicorn

# windows version
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

# # ubuntu version
# CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]