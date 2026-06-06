"""
test_schemas.py - Test Pydantic schemas (data validation)
Tidak perlu koneksi database atau MinIO
"""
import pytest
from uuid import uuid4
from datetime import datetime
from pydantic import ValidationError


class TestUserSchemas:
    """Test user-related schemas"""

    def test_user_base_valid_email(self):
        """Test valid email format"""
        from schemas import UserBase
        user = UserBase(email="test@example.com")
        assert user.email == "test@example.com"

    def test_user_base_invalid_email(self):
        """Test invalid email format rejected"""
        from schemas import UserBase
        with pytest.raises(ValidationError):
            UserBase(email="not-an-email")

    def test_user_login_valid(self):
        """Test valid login data"""
        from schemas import UserLogin
        login = UserLogin(email="test@example.com", password="password123")
        assert login.email == "test@example.com"
        assert login.password == "password123"

    def test_user_login_missing_password(self):
        """Test login without password fails"""
        from schemas import UserLogin
        with pytest.raises(ValidationError):
            UserLogin(email="test@example.com")

    def test_user_register_valid(self):
        """Test valid registration"""
        from schemas import UserRegister
        user = UserRegister(
            email="test@example.com",
            password="securepassword123",
            full_name="Test User"
        )
        assert user.email == "test@example.com"
        assert user.password == "securepassword123"

    def test_user_register_short_password(self):
        """Test password kurang dari 8 karakter"""
        from schemas import UserRegister
        with pytest.raises(ValidationError):
            UserRegister(email="test@example.com", password="short")

    def test_user_register_password_exactly_8(self):
        """Test password exactly 8 characters works"""
        from schemas import UserRegister
        user = UserRegister(email="test@example.com", password="exactly8")
        assert user.password == "exactly8"

    def test_user_register_optional_full_name(self):
        """Test full_name is optional"""
        from schemas import UserRegister
        user = UserRegister(
            email="test@example.com",
            password="securepassword123"
        )
        assert user.full_name is None

    def test_user_out_model(self):
        """Test UserOut schema"""
        from schemas import UserOut
        user_id = uuid4()
        user = UserOut(
            id=user_id,
            email="test@example.com",
            full_name="Test User",
            penyimpanan_terpakai_byte=0,
            kuota_penyimpanan_byte=10 * 1024 * 1024 * 1024
        )
        assert user.id == user_id
        assert user.email == "test@example.com"

    def test_user_me_response_model(self):
        """Test UserMeResponse schema"""
        from schemas import UserMeResponse
        user_id = uuid4()
        response = UserMeResponse(
            id=user_id,
            email="test@example.com",
            full_name="Test User",
            penyimpanan_terpakai_byte=1024,
            kuota_penyimpanan_byte=10 * 1024 * 1024 * 1024
        )
        assert response.id == user_id


class TestTokenSchemas:
    """Test token-related schemas"""

    def test_token_valid(self):
        """Test valid token schema"""
        from schemas import Token
        token = Token(access_token="jwt.token.here", token_type="bearer")
        assert token.access_token == "jwt.token.here"
        assert token.token_type == "bearer"

    def test_token_missing_access_token(self):
        """Test token without access_token fails"""
        from schemas import Token
        with pytest.raises(ValidationError):
            Token(token_type="bearer")

    def test_token_payload_valid(self):
        """Test TokenPayload schema"""
        from schemas import TokenPayload
        payload = TokenPayload(sub=str(uuid4()))
        assert payload.sub is not None

    def test_token_payload_optional_sub(self):
        """Test TokenPayload sub is optional"""
        from schemas import TokenPayload
        payload = TokenPayload()
        assert payload.sub is None


class TestDokumenSchemas:
    """Test document-related schemas"""

    def test_dokumen_out_valid(self):
        """Test valid document output schema"""
        from schemas import DokumenOut
        dokumen = DokumenOut(
            id=uuid4(),
            nama_file_asli="document.pdf",
            status="uploaded",
            ukuran_byte=1024 * 100,
            waktu_upload=datetime.now(),
            id_label_final=None
        )
        assert dokumen.nama_file_asli == "document.pdf"
        assert dokumen.status == "uploaded"

    def test_dokumen_out_optional_fields(self):
        """Test document with optional fields"""
        from schemas import DokumenOut
        dokumen = DokumenOut(
            id=uuid4(),
            nama_file_asli="document.pdf",
            status="uploaded",
            ukuran_byte=1024,
            waktu_upload=datetime.now(),
            id_label_final=None
        )
        assert dokumen.nama_file_sistem is None
        assert dokumen.hasil_klasifikasi is None

    def test_konfirmasi_dokumen_valid(self):
        """Test valid confirmation schema"""
        from schemas import KonfirmasiDokumen
        konfirmasi = KonfirmasiDokumen(
            id_label_final=1,
            tags=["important", "semester_1"]
        )
        assert konfirmasi.id_label_final == 1
        assert len(konfirmasi.tags) == 2

    def test_konfirmasi_dokumen_empty_tags(self):
        """Test confirmation with no tags"""
        from schemas import KonfirmasiDokumen
        konfirmasi = KonfirmasiDokumen(id_label_final=1, tags=[])
        assert konfirmasi.tags == []

    def test_konfirmasi_payload_valid(self):
        """Test KonfirmasiPayload schema"""
        from schemas import KonfirmasiPayload
        payload = KonfirmasiPayload(
            nama_file_asli="renamed.pdf",
            status_klasifikasi="confirmed",
            tags=["verified"],
            id_label_final=2
        )
        assert payload.nama_file_asli == "renamed.pdf"

    def test_konfirmasi_payload_all_optional(self):
        """Test KonfirmasiPayload all fields optional"""
        from schemas import KonfirmasiPayload
        payload = KonfirmasiPayload()
        assert payload.nama_file_asli is None
        assert payload.tags == []


class TestPasswordResetSchemas:
    """Test password reset schemas"""

    def test_forgot_password_valid(self):
        """Test valid forgot password request"""
        from schemas import ForgotPasswordRequest
        request = ForgotPasswordRequest(email="user@example.com")
        assert request.email == "user@example.com"

    def test_forgot_password_invalid_email(self):
        """Test invalid email rejected"""
        from schemas import ForgotPasswordRequest
        with pytest.raises(ValidationError):
            ForgotPasswordRequest(email="invalid-email")

    def test_reset_password_valid(self):
        """Test valid reset password request"""
        from schemas import ResetPasswordRequest
        request = ResetPasswordRequest(
            token="valid_token",
            new_password="newpassword123"
        )
        assert request.token == "valid_token"
        assert request.new_password == "newpassword123"

    def test_reset_password_short_password(self):
        """Test reset with short password fails"""
        from schemas import ResetPasswordRequest
        with pytest.raises(ValidationError):
            ResetPasswordRequest(token="token", new_password="short")

    def test_reset_password_exactly_8_chars(self):
        """Test reset password with exactly 8 characters works"""
        from schemas import ResetPasswordRequest
        request = ResetPasswordRequest(token="token", new_password="exactly8")
        assert request.new_password == "exactly8"


class TestSchemaEdgeCases:
    """Test edge cases for schemas"""

    def test_email_format_validation(self):
        """Test email format validation"""
        from schemas import UserBase
        invalid_emails = [
            "not-an-email",
            "@example.com",
            "user@",
            "user name@example.com",
        ]
        for email in invalid_emails:
            with pytest.raises(ValidationError):
                UserBase(email=email)

    def test_password_whitespace_handling(self):
        """Test password with spaces works"""
        from schemas import UserRegister
        user = UserRegister(
            email="test@example.com",
            password="pass word1"
        )
        assert user.password == "pass word1"

    def test_unicode_in_full_name(self):
        """Test unicode in full_name"""
        from schemas import UserRegister
        user = UserRegister(
            email="test@example.com",
            password="password123",
            full_name="Üser Näme 日本語"
        )
        assert user.full_name == "Üser Näme 日本語"

    def test_special_characters_in_tags(self):
        """Test special characters in tags"""
        from schemas import KonfirmasiDokumen
        konfirmasi = KonfirmasiDokumen(
            id_label_final=1,
            tags=["tag-with-dash", "tag_with_underscore", "tag.with.dots"]
        )
        assert len(konfirmasi.tags) == 3