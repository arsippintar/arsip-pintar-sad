"""
test_auth_functions.py - Test authentication functions
Tidak perlu koneksi database atau MinIO
"""
import pytest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from pydantic import ValidationError


class TestPasswordHashing:
    """Test password hashing functions"""

    def test_get_password_hash_creates_hash(self):
        """Test password hashing creates non-empty hash"""
        from main import get_password_hash
        password = "securepassword123"
        hashed = get_password_hash(password)
        assert hashed is not None
        assert len(hashed) > 0
        assert hashed != password

    def test_get_password_hash_different_for_same_password(self):
        """Test same password produces different hashes (salt)"""
        from main import get_password_hash
        password = "securepassword123"
        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)
        assert hash1 != hash2

    def test_get_password_hash_minimum_length(self):
        """Test hash has sufficient length (argon2)"""
        from main import get_password_hash
        password = "testpassword123"
        hashed = get_password_hash(password)
        assert len(hashed) >= 50

    def test_verify_password_correct(self):
        """Test verifying correct password returns True"""
        from main import get_password_hash, verify_password
        password = "securepassword123"
        hashed = get_password_hash(password)
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Test verifying wrong password returns False"""
        from main import get_password_hash, verify_password
        password = "securepassword123"
        hashed = get_password_hash(password)
        assert verify_password("wrongpassword", hashed) is False

    def test_verify_password_empty(self):
        """Test verifying empty password returns False"""
        from main import get_password_hash, verify_password
        password = "securepassword123"
        hashed = get_password_hash(password)
        assert verify_password("", hashed) is False

    def test_verify_password_special_characters(self):
        """Test password with special characters"""
        from main import get_password_hash, verify_password
        password = "P@$$w0rd!#$%^&*()"
        hashed = get_password_hash(password)
        assert verify_password(password, hashed) is True


class TestTokenCreation:
    """Test JWT token creation functions"""

    def test_create_access_token_basic(self):
        """Test creating basic access token"""
        from main import create_access_token
        from jose import jwt

        data = {"sub": str(uuid4())}
        token = create_access_token(data=data)

        assert token is not None
        assert len(token) > 0

        decoded = jwt.decode(token, "test-secret-key-12345", algorithms=["HS256"])
        assert decoded["sub"] == data["sub"]

    def test_create_access_token_with_expiry(self):
        """Test creating token with custom expiry"""
        from main import create_access_token
        from jose import jwt

        data = {"sub": str(uuid4())}
        expires = timedelta(minutes=30)
        token = create_access_token(data=data, expires_delta=expires)

        decoded = jwt.decode(token, "test-secret-key-12345", algorithms=["HS256"])
        exp_time = datetime.fromtimestamp(decoded["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)
        diff = (exp_time - now).total_seconds()

        assert 29 * 60 <= diff <= 31 * 60

    def test_create_access_token_default_expiry(self):
        """Test access token uses default 10 minute expiry"""
        from main import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
        from jose import jwt

        data = {"sub": str(uuid4())}
        token = create_access_token(data=data)

        decoded = jwt.decode(token, "test-secret-key-12345", algorithms=["HS256"])
        exp_time = datetime.fromtimestamp(decoded["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)
        diff = (exp_time - now).total_seconds()

        assert ACCESS_TOKEN_EXPIRE_MINUTES == 10
        assert 9 * 60 <= diff <= 11 * 60

    def test_create_access_token_expired(self):
        """Test creating expired token"""
        from main import create_access_token
        from jose import jwt, ExpiredSignatureError

        data = {"sub": str(uuid4())}
        token = create_access_token(
            data=data,
            expires_delta=timedelta(minutes=-1)
        )

        # Verify token is rejected as expired
        with pytest.raises(ExpiredSignatureError):
            jwt.decode(token, "test-secret-key-12345", algorithms=["HS256"])

    def test_create_refresh_token_basic(self):
        """Test creating refresh token"""
        from main import create_refresh_token
        from jose import jwt

        data = {"sub": str(uuid4())}
        token = create_refresh_token(data=data)

        decoded = jwt.decode(token, "test-secret-key-12345", algorithms=["HS256"])
        assert decoded["sub"] == data["sub"]
        assert decoded["type"] == "refresh"

    def test_refresh_token_longer_expiry_than_access(self):
        """Test refresh token has longer expiry than access token"""
        from main import create_access_token, create_refresh_token
        from main import ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS
        from jose import jwt

        data = {"sub": str(uuid4())}
        access_token = create_access_token(data=data)
        refresh_token = create_refresh_token(data=data)

        access_decoded = jwt.decode(access_token, "test-secret-key-12345", algorithms=["HS256"])
        refresh_decoded = jwt.decode(refresh_token, "test-secret-key-12345", algorithms=["HS256"])

        access_exp = datetime.fromtimestamp(access_decoded["exp"], tz=timezone.utc)
        refresh_exp = datetime.fromtimestamp(refresh_decoded["exp"], tz=timezone.utc)

        assert REFRESH_TOKEN_EXPIRE_DAYS == 1
        assert refresh_exp > access_exp

    def test_token_contains_expected_claims(self):
        """Test token contains required claims"""
        from main import create_access_token
        from jose import jwt

        user_id = str(uuid4())
        data = {"sub": user_id}
        token = create_access_token(data=data)

        decoded = jwt.decode(token, "test-secret-key-12345", algorithms=["HS256"])

        assert "sub" in decoded
        assert "exp" in decoded
        assert decoded["sub"] == user_id


class TestPasswordPolicy:
    """Test password policy enforcement"""

    def test_password_minimum_length_enforced(self):
        """Test minimum password length is enforced"""
        from schemas import UserRegister
        with pytest.raises(ValidationError):
            UserRegister(email="test@example.com", password="short")

    def test_password_valid_length(self):
        """Test valid password length passes"""
        from schemas import UserRegister
        user = UserRegister(
            email="test@example.com",
            password="securepassword123"
        )
        assert user.password == "securepassword123"

    def test_password_maximum_length_reasonable(self):
        """Test very long password works"""
        from schemas import UserRegister
        long_password = "a" * 100
        user = UserRegister(
            email="test@example.com",
            password=long_password
        )
        assert len(user.password) == 100