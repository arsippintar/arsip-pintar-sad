"""
conftest.py - Simple pytest configuration with minimal mocks
Tidak perlu koneksi database atau MinIO
"""
import os
import sys
from unittest.mock import MagicMock, patch
from uuid import uuid4

# Set environment variables
os.environ["SECRET_KEY"] = "test-secret-key-12345"
os.environ["ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "10"
os.environ["REFRESH_TOKEN_EXPIRE_DAYS"] = "1"
os.environ["MINIO_URL"] = "localhost:9000"
os.environ["MINIO_ACCESS_KEY"] = "test"
os.environ["MINIO_SECRET_KEY"] = "test"
os.environ["BUCKET_NAME"] = "test-bucket"
os.environ["SMTP_SERVER"] = "smtp.test.com"
os.environ["SMTP_PORT"] = "587"
os.environ["SENDER_EMAIL"] = "test@test.com"
os.environ["SENDER_PASSWORD"] = "test"
os.environ["DB_USER"] = "test"
os.environ["DB_PASSWORD"] = "test"
os.environ["DB_HOST"] = "localhost"
os.environ["DB_PORT"] = "5432"
os.environ["DB_NAME"] = "test_db"
os.environ["ALLOWED_ORIGINS"] = "http://localhost:5173"
os.environ["VITE_APP_NAME"] = "Arsip Pintar"
os.environ["FRONTEND_HOST"] = "test.example.com"
os.environ["FRONTEND_RESET_PATH"] = "/reset-password"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ==================== MOCK MINIO ====================
class MockMinioClient:
    def __init__(self, *args, **kwargs):
        pass
    def bucket_exists(self, bucket_name):
        return True
    def make_bucket(self, bucket_name):
        pass
    def put_object(self, bucket, name, data, size, content_type=None):
        pass
    def get_object(self, bucket, name):
        mock_response = MagicMock()
        mock_response.read.return_value = b"fake pdf content"
        mock_response.close.return_value = None
        mock_response.release_conn.return_value = None
        return mock_response
    def remove_object(self, bucket, name):
        pass
    def copy_object(self, bucket, dest, source):
        pass

# Mock minio module
mock_minio_module = MagicMock()
mock_minio_module.Minio = MockMinioClient
sys.modules['minio'] = mock_minio_module
sys.modules['minio.commonconfig'] = MagicMock()

# ==================== PATCH DATABASE CONNECTION ====================
# Patch before importing main
import database as db_module
db_module.engine = MagicMock()  # Replace with mock engine

# Also patch models.Base.metadata.create_all
import models
original_create_all = models.Base.metadata.create_all
def mock_create_all(*args, **kwargs):
    pass  # Do nothing, skip table creation
models.Base.metadata.create_all = mock_create_all

# ==================== IMPORT MAIN ====================
import main

# ==================== FIXTURES ====================
import pytest

@pytest.fixture
def sample_user_data():
    """Sample user registration data"""
    return {
        "email": f"test_{uuid4().hex[:8]}@example.com",
        "password": "securepassword123",
        "full_name": "Test User"
    }

@pytest.fixture
def sample_pdf_bytes():
    """Sample PDF file bytes"""
    return b"%PDF-1.4\n1 0 obj\n<<\n>>\nendobj\ntrailer\n<<\n>>\n%%EOF"

@pytest.fixture
def sample_image_bytes():
    """Sample image file bytes"""
    from io import BytesIO
    from PIL import Image
    img = Image.new('RGB', (100, 100), color='white')
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()

@pytest.fixture
def valid_token():
    """Generate valid JWT token"""
    from jose import jwt
    from datetime import datetime, timedelta, timezone

    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10)
        },
        "test-secret-key-12345",
        algorithm="HS256"
    )
    return token

@pytest.fixture
def auth_headers(valid_token):
    """Authorization headers"""
    return {"Authorization": f"Bearer {valid_token}"}

@pytest.fixture
def mock_db_session():
    """Mock database session"""
    return MagicMock()