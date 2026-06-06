"""
test_utils_functions.py - Test utility functions
Tidak perlu koneksi database atau MinIO
"""
import pytest
import re
from uuid import uuid4


class TestTextCleaning:
    """Test text cleaning functions"""

    def test_bersihkan_teks_removes_numbers(self):
        """Test numbers are removed from text"""
        from main import bersihkan_teks
        text = "Document123 tahun 2024"
        result = bersihkan_teks(text)
        assert "123" not in result
        assert "2024" not in result

    def test_bersihkan_teks_removes_special_chars(self):
        """Test special characters are removed"""
        from main import bersihkan_teks
        text = "Doc!@#$%^&*()ument"
        result = bersihkan_teks(text)
        assert "!" not in result
        assert "@" not in result
        assert "#" not in result

    def test_bersihkan_teks_converts_to_lowercase(self):
        """Test text is converted to lowercase"""
        from main import bersihkan_teks
        text = "DOCUMENT Dengan Huruf BESAR"
        result = bersihkan_teks(text)
        assert result.islower()

    def test_bersihkan_teks_preserves_spaces(self):
        """Test spaces are preserved"""
        from main import bersihkan_teks
        text = "Document dengan spasi"
        result = bersihkan_teks(text)
        assert " " in result

    def test_bersihkan_teks_preserves_letters(self):
        """Test letters are preserved"""
        from main import bersihkan_teks
        text = "Document dengan huruf"
        result = bersihkan_teks(text)
        assert re.match(r'^[a-z\s]+$', result) is not None

    def test_bersihkan_teks_empty_string(self):
        """Test empty string handling"""
        from main import bersihkan_teks
        result = bersihkan_teks("")
        assert result == ""

    def test_bersihkan_teks_removes_punctuation(self):
        """Test punctuation is removed"""
        from main import bersihkan_teks
        text = "Hello, World! How are you?"
        result = bersihkan_teks(text)
        assert "," not in result
        assert "!" not in result
        assert "?" not in result

    def test_bersihkan_teks_indonesian_text(self):
        """Test Indonesian text cleaning"""
        from main import bersihkan_teks
        text = "Kartu Hasil Studi Semester 1"
        result = bersihkan_teks(text)
        assert "kartu" in result or "hasil" in result or "studi" in result


class TestFileValidation:
    """Test file validation constants"""

    def test_allowed_extensions(self):
        """Test allowed file extensions are defined"""
        from main import ALLOWED_EXTENSIONS
        expected = {"pdf", "jpg", "jpeg", "png"}
        assert ALLOWED_EXTENSIONS == expected

    def test_max_file_size(self):
        """Test max file size is 5MB"""
        from main import MAX_FILE_SIZE
        assert MAX_FILE_SIZE == 5 * 1024 * 1024

    def test_extension_validation_pdf(self):
        """Test PDF extension validation"""
        extensions = ["pdf", "PDF", "Pdf"]
        for ext in extensions:
            assert ext.lower() in ["pdf", "jpg", "jpeg", "png"]

    def test_extension_validation_image(self):
        """Test image extension validation"""
        extensions = ["jpg", "jpeg", "png"]
        for ext in extensions:
            assert ext.lower() in ["pdf", "jpg", "jpeg", "png"]

    def test_extension_not_allowed(self):
        """Test unsupported extensions are rejected"""
        disallowed = ["exe", "bat", "sh", "doc", "docx"]
        from main import ALLOWED_EXTENSIONS
        for ext in disallowed:
            assert ext not in ALLOWED_EXTENSIONS


class TestConfiguration:
    """Test application configuration"""

    def test_secret_key_exists(self):
        """Test SECRET_KEY is defined"""
        from main import SECRET_KEY
        assert SECRET_KEY is not None
        assert len(SECRET_KEY) > 0

    def test_algorithm_is_hs256(self):
        """Test ALGORITHM is HS256"""
        from main import ALGORITHM
        assert ALGORITHM == "HS256"

    def test_token_expiry_configured(self):
        """Test token expiry is configured"""
        from main import ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS
        assert ACCESS_TOKEN_EXPIRE_MINUTES == 10
        assert REFRESH_TOKEN_EXPIRE_DAYS == 1


class TestMLModelFunctions:
    """Test ML model related functions"""

    def test_classify_text_function_exists(self):
        """Test classify_text function exists"""
        from ml_model.classifier import classify_text
        assert callable(classify_text)

    def test_classify_text_returns_dict(self):
        """Test classify_text returns dictionary with expected keys"""
        from ml_model.classifier import classify_text
        result = classify_text("Sample document text")
        assert isinstance(result, dict)
        assert "label" in result
        assert "confidence" in result
        assert "status" in result

    def test_classify_text_confidence_range(self):
        """Test confidence is between 0 and 1"""
        from ml_model.classifier import classify_text
        result = classify_text("Transkrip nilai semester 1")
        assert 0 <= result["confidence"] <= 1

    def test_classify_text_status_values(self):
        """Test status is either classified or needs_review"""
        from ml_model.classifier import classify_text
        result = classify_text("Dokumen testing")
        assert result["status"] in ["classified", "needs_review"]

    def test_classify_text_label_format(self):
        """Test label is a string"""
        from ml_model.classifier import classify_text
        result = classify_text("Kartu hasil studi")
        assert isinstance(result["label"], str)
        assert len(result["label"]) > 0

    def test_extract_text_function_exists(self):
        """Test extract_text_from_pdf_bytes function exists"""
        from ml_model.pdf_extractor import extract_text_from_pdf_bytes
        assert callable(extract_text_from_pdf_bytes)


class TestErrorHandling:
    """Test error handling utilities"""

    def test_http_exception_creation(self):
        """Test HTTPException can be created"""
        from fastapi import HTTPException
        exc = HTTPException(status_code=404, detail="Not found")
        assert exc.status_code == 404
        assert exc.detail == "Not found"

    def test_http_exception_with_headers(self):
        """Test HTTPException with headers"""
        from fastapi import HTTPException
        exc = HTTPException(
            status_code=401,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Bearer"}
        )
        assert exc.headers == {"WWW-Authenticate": "Bearer"}


class TestStringProcessing:
    """Test string processing utilities"""

    def test_filename_extension_extraction(self):
        """Test extracting file extension"""
        test_cases = [
            ("document.pdf", "pdf"),
            ("image.jpg", "jpg"),
            ("photo.JPEG", "jpeg"),
            ("scan.png", "png"),
        ]
        for filename, expected in test_cases:
            ext = filename.split(".")[-1].lower()
            assert ext == expected

    def test_path_construction(self):
        """Test path construction for MinIO"""
        document_id = uuid4()
        ext = "pdf"
        minio_path = f"{document_id}.{ext}"
        assert minio_path.endswith(".pdf")
        assert str(document_id) in minio_path

    def test_renamed_file_pattern(self):
        """Test renamed file pattern"""
        label = "KHS"
        doc_id = "abc123"
        date = "20240101"
        ext = "pdf"
        new_name = f"{label}_{doc_id}_{date}.{ext}"
        assert new_name == "KHS_abc123_20240101.pdf"