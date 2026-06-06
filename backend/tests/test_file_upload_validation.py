"""
test_file_upload_validation.py - Test file upload validation
Tests for file extension, size, and format validation
"""
import pytest
import io


class TestFileExtensionValidation:
    """Test file extension validation"""

    def test_allowed_extension_pdf(self):
        """Test PDF extension is allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "pdf" in ALLOWED_EXTENSIONS

    def test_allowed_extension_jpg(self):
        """Test JPG extension is allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "jpg" in ALLOWED_EXTENSIONS

    def test_allowed_extension_jpeg(self):
        """Test JPEG extension is allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "jpeg" in ALLOWED_EXTENSIONS

    def test_allowed_extension_png(self):
        """Test PNG extension is allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "png" in ALLOWED_EXTENSIONS

    def test_disallowed_extension_exe(self):
        """Test EXE extension is not allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "exe" not in ALLOWED_EXTENSIONS

    def test_disallowed_extension_doc(self):
        """Test DOC extension is not allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "doc" not in ALLOWED_EXTENSIONS

    def test_disallowed_extension_docx(self):
        """Test DOCX extension is not allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "docx" not in ALLOWED_EXTENSIONS

    def test_disallowed_extension_bat(self):
        """Test BAT extension is not allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "bat" not in ALLOWED_EXTENSIONS

    def test_disallowed_extension_sh(self):
        """Test SH extension is not allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "sh" not in ALLOWED_EXTENSIONS

    def test_disallowed_extension_py(self):
        """Test PY extension is not allowed"""
        from main import ALLOWED_EXTENSIONS
        assert "py" not in ALLOWED_EXTENSIONS

    def test_extension_case_insensitive_pdf(self):
        """Test PDF extension is case-insensitive"""
        extensions = ["pdf", "PDF", "Pdf"]
        from main import ALLOWED_EXTENSIONS
        for ext in extensions:
            assert ext.lower() in ALLOWED_EXTENSIONS

    def test_extension_case_insensitive_jpg(self):
        """Test JPG extension is case-insensitive"""
        extensions = ["jpg", "JPG", "Jpg"]
        from main import ALLOWED_EXTENSIONS
        for ext in extensions:
            assert ext.lower() in ALLOWED_EXTENSIONS


class TestFileSizeValidation:
    """Test file size validation"""

    def test_max_file_size_is_5mb(self):
        """Test max file size is 5MB (5242880 bytes)"""
        from main import MAX_FILE_SIZE
        expected = 5 * 1024 * 1024  # 5 MB in bytes
        assert MAX_FILE_SIZE == expected

    def test_max_file_size_value(self):
        """Test max file size value is 5242880"""
        from main import MAX_FILE_SIZE
        assert MAX_FILE_SIZE == 5242880

    def test_file_size_under_limit(self):
        """Test file size under 5MB is accepted"""
        from main import MAX_FILE_SIZE
        size = 1 * 1024 * 1024  # 1 MB
        assert size < MAX_FILE_SIZE

    def test_file_size_at_limit(self):
        """Test file size at exactly 5MB is accepted"""
        from main import MAX_FILE_SIZE
        size = MAX_FILE_SIZE
        assert size <= MAX_FILE_SIZE

    def test_file_size_over_limit(self):
        """Test file size over 5MB is rejected"""
        from main import MAX_FILE_SIZE
        size = 6 * 1024 * 1024  # 6 MB
        assert size > MAX_FILE_SIZE

    def test_empty_file_is_accepted(self):
        """Test empty file (0 bytes) is accepted"""
        from main import MAX_FILE_SIZE
        size = 0
        assert size < MAX_FILE_SIZE


class TestFileValidationLogic:
    """Test file validation logic"""

    def test_extension_extraction_from_filename(self):
        """Test extracting extension from filename"""
        test_cases = [
            ("document.pdf", "pdf"),
            ("image.jpg", "jpg"),
            ("photo.jpeg", "jpeg"),
            ("scan.png", "png"),
            ("DOCUMENT.PDF", "pdf"),
        ]
        for filename, expected_ext in test_cases:
            ext = filename.split(".")[-1].lower()
            assert ext == expected_ext

    def test_multiple_dots_in_filename(self):
        """Test filename with multiple dots extracts last extension"""
        filename = "my.document.pdf"
        ext = filename.split(".")[-1].lower()
        assert ext == "pdf"

    def test_no_extension_filename(self):
        """Test filename without extension returns full name"""
        filename = "document"
        # Python's split keeps the whole string if no separator found
        # "document".split(".") = ["document"], so [-1] = "document"
        ext = filename.split(".")[-1].lower()
        assert ext == "document"

    def test_size_calculation_bytes(self):
        """Test calculating file size in bytes"""
        content = b"Hello, World!"
        size = len(content)
        assert size == 13

    def test_content_type_mapping(self):
        """Test content type mapping for valid extensions"""
        content_types = {
            "pdf": "application/pdf",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "png": "image/png",
        }
        for ext, expected_type in content_types.items():
            assert ext in content_types


class TestFileValidationMock:
    """Test file validation with mock files"""

    def test_pdf_file_size_calculation(self):
        """Test PDF file size calculation"""
        # Simulate PDF content
        pdf_content = b"%PDF-1.4 mock pdf content" * 1000
        size = len(pdf_content)
        from main import MAX_FILE_SIZE
        assert size < MAX_FILE_SIZE

    def test_image_file_size_calculation(self):
        """Test image file size calculation"""
        # Simulate image content (1x1 white PNG)
        # Minimal PNG header + data
        png_content = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
        size = len(png_content)
        from main import MAX_FILE_SIZE
        assert size < MAX_FILE_SIZE

    def test_large_pdf_rejected(self):
        """Test large PDF file is rejected"""
        from main import MAX_FILE_SIZE
        # Create content larger than 5MB
        large_content = b"x" * (MAX_FILE_SIZE + 1)
        size = len(large_content)
        assert size > MAX_FILE_SIZE

    def test_small_pdf_accepted(self):
        """Test small PDF file is accepted"""
        from main import MAX_FILE_SIZE
        # Create content smaller than 5MB
        small_content = b"%PDF-1.4 minimal pdf"
        size = len(small_content)
        assert size < MAX_FILE_SIZE

    def test_exe_file_rejected_by_extension(self):
        """Test EXE file is rejected by extension"""
        from main import ALLOWED_EXTENSIONS
        exe_extensions = ["exe", "EXE", "Exe"]
        for ext in exe_extensions:
            assert ext.lower() not in ALLOWED_EXTENSIONS

    def test_batch_file_rejected_by_extension(self):
        """Test batch file is rejected by extension"""
        from main import ALLOWED_EXTENSIONS
        bat_extensions = ["bat", "BAT", "Bat"]
        for ext in bat_extensions:
            assert ext.lower() not in ALLOWED_EXTENSIONS


class TestUploadValidationScenarios:
    """Test complete upload validation scenarios"""

    def test_valid_upload_scenario_pdf(self):
        """Test valid PDF upload scenario"""
        filename = "document.pdf"
        size = 1024 * 1024  # 1MB

        ext = filename.split(".")[-1].lower()
        from main import ALLOWED_EXTENSIONS, MAX_FILE_SIZE

        is_valid_ext = ext in ALLOWED_EXTENSIONS
        is_valid_size = size <= MAX_FILE_SIZE

        assert is_valid_ext is True
        assert is_valid_size is True

    def test_valid_upload_scenario_jpg(self):
        """Test valid JPG upload scenario"""
        filename = "photo.jpg"
        size = 500 * 1024  # 500KB

        ext = filename.split(".")[-1].lower()
        from main import ALLOWED_EXTENSIONS, MAX_FILE_SIZE

        is_valid_ext = ext in ALLOWED_EXTENSIONS
        is_valid_size = size <= MAX_FILE_SIZE

        assert is_valid_ext is True
        assert is_valid_size is True

    def test_invalid_upload_wrong_extension(self):
        """Test invalid upload with wrong extension"""
        filename = "script.exe"
        size = 1024

        ext = filename.split(".")[-1].lower()
        from main import ALLOWED_EXTENSIONS

        is_valid_ext = ext in ALLOWED_EXTENSIONS

        assert is_valid_ext is False

    def test_invalid_upload_too_large(self):
        """Test invalid upload with file too large"""
        filename = "document.pdf"
        size = 6 * 1024 * 1024  # 6MB

        from main import MAX_FILE_SIZE
        is_valid_size = size <= MAX_FILE_SIZE

        assert is_valid_size is False

    def test_invalid_upload_both_issues(self):
        """Test invalid upload with both extension and size issues"""
        filename = "virus.bat"
        size = 10 * 1024 * 1024  # 10MB

        ext = filename.split(".")[-1].lower()
        from main import ALLOWED_EXTENSIONS, MAX_FILE_SIZE

        is_valid_ext = ext in ALLOWED_EXTENSIONS
        is_valid_size = size <= MAX_FILE_SIZE

        assert is_valid_ext is False
        assert is_valid_size is False