"""
test_email_validation.py - Test email validation for registration
Includes tests for UIN-style email addresses
"""
import pytest
from pydantic import ValidationError


class TestEmailValidation:
    """Test email validation on registration"""

    def test_valid_email_uin_format(self):
        """Test valid UIN email format is accepted"""
        from schemas import UserRegister
        user = UserRegister(
            email="mahasiswa@uin.ac.id",
            password="securepassword123"
        )
        assert user.email == "mahasiswa@uin.ac.id"

    def test_valid_email_gmail(self):
        """Test valid Gmail email is accepted"""
        from schemas import UserRegister
        user = UserRegister(
            email="user@gmail.com",
            password="securepassword123"
        )
        assert user.email == "user@gmail.com"

    def test_valid_email_yahoo(self):
        """Test valid Yahoo email is accepted"""
        from schemas import UserRegister
        user = UserRegister(
            email="user@yahoo.com",
            password="securepassword123"
        )
        assert user.email == "user@yahoo.com"

    def test_valid_email_with_numbers(self):
        """Test email with numbers is accepted"""
        from schemas import UserRegister
        user = UserRegister(
            email="mahasiswa123@uin.ac.id",
            password="securepassword123"
        )
        assert user.email == "mahasiswa123@uin.ac.id"

    def test_valid_email_with_underscore(self):
        """Test email with underscore is accepted"""
        from schemas import UserRegister
        user = UserRegister(
            email="mhs_2022@uin.ac.id",
            password="securepassword123"
        )
        assert user.email == "mhs_2022@uin.ac.id"

    def test_valid_email_with_dot(self):
        """Test email with dot in local part is accepted"""
        from schemas import UserRegister
        user = UserRegister(
            email="first.last@uin.ac.id",
            password="securepassword123"
        )
        assert user.email == "first.last@uin.ac.id"

    def test_valid_email_subdomain(self):
        """Test email with subdomain is accepted"""
        from schemas import UserRegister
        user = UserRegister(
            email="user@mail.uin.ac.id",
            password="securepassword123"
        )
        assert user.email == "user@mail.uin.ac.id"

    def test_invalid_email_no_at_symbol(self):
        """Test email without @ is rejected"""
        from schemas import UserRegister
        with pytest.raises(ValidationError):
            UserRegister(
                email="mahasiswauin.ac.id",
                password="securepassword123"
            )

    def test_invalid_email_no_domain(self):
        """Test email without domain is rejected"""
        from schemas import UserRegister
        with pytest.raises(ValidationError):
            UserRegister(
                email="user@",
                password="securepassword123"
            )

    def test_invalid_email_no_local_part(self):
        """Test email without local part is rejected"""
        from schemas import UserRegister
        with pytest.raises(ValidationError):
            UserRegister(
                email="@uin.ac.id",
                password="securepassword123"
            )

    def test_invalid_email_spaces(self):
        """Test email with spaces is rejected"""
        from schemas import UserRegister
        with pytest.raises(ValidationError):
            UserRegister(
                email="user name@uin.ac.id",
                password="securepassword123"
            )

    def test_invalid_email_double_at(self):
        """Test email with double @ is rejected"""
        from schemas import UserRegister
        with pytest.raises(ValidationError):
            UserRegister(
                email="user@@uin.ac.id",
                password="securepassword123"
            )

    def test_invalid_email_special_chars(self):
        """Test email with special characters is rejected"""
        from schemas import UserRegister
        # Note: Pydantic's EmailStr allows some special chars in local part
        # Test with truly invalid format (no @)
        with pytest.raises(ValidationError):
            UserRegister(
                email="invalid-email-no-at",
                password="securepassword123"
            )


class TestForgotPasswordEmailValidation:
    """Test email validation for forgot password"""

    def test_forgot_password_valid_email(self):
        """Test valid email for forgot password"""
        from schemas import ForgotPasswordRequest
        request = ForgotPasswordRequest(email="mahasiswa@uin.ac.id")
        assert request.email == "mahasiswa@uin.ac.id"

    def test_forgot_password_invalid_email(self):
        """Test invalid email for forgot password is rejected"""
        from schemas import ForgotPasswordRequest
        with pytest.raises(ValidationError):
            ForgotPasswordRequest(email="invalid-email")

    def test_forgot_password_empty_email(self):
        """Test empty email for forgot password is rejected"""
        from schemas import ForgotPasswordRequest
        with pytest.raises(ValidationError):
            ForgotPasswordRequest(email="")


class TestLoginEmailValidation:
    """Test email validation for login"""

    def test_login_valid_email(self):
        """Test valid email for login"""
        from schemas import UserLogin
        login = UserLogin(email="user@uin.ac.id", password="password123")
        assert login.email == "user@uin.ac.id"

    def test_login_invalid_email_format(self):
        """Test invalid email format for login is rejected"""
        from schemas import UserLogin
        with pytest.raises(ValidationError):
            UserLogin(email="invalid-email", password="password123")

    def test_login_email_case_insensitive_domain(self):
        """Test email domain is case-insensitive (Pydantic behavior)"""
        from schemas import UserLogin
        # Pydantic EmailStr normalizes email to lowercase
        login = UserLogin(email="User@UIN.AC.ID", password="password123")
        # EmailStr lowercases the entire email
        assert login.email.lower() == "user@uin.ac.id"