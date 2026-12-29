import pytest

from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_password_hash_and_verify() -> None:
    hashed = hash_password("MySecurePass!123")
    assert hashed != "MySecurePass!123"
    assert verify_password("MySecurePass!123", hashed) is True
    assert verify_password("WrongPass!123", hashed) is False


def test_access_token_roundtrip() -> None:
    token, jti, _exp = create_access_token("user-123", {"email": "a@b.com"})
    claims = decode_token(token, expected_type="access")
    assert claims["sub"] == "user-123"
    assert claims["jti"] == jti
    assert claims["email"] == "a@b.com"


def test_refresh_token_rejected_as_access() -> None:
    refresh, _jti, _exp = create_refresh_token("user-123")
    with pytest.raises(UnauthorizedError):
        decode_token(refresh, expected_type="access")
    claims = decode_token(refresh, expected_type="refresh")
    assert claims["sub"] == "user-123"


def test_invalid_token_rejected() -> None:
    with pytest.raises(UnauthorizedError):
        decode_token("not-a-valid-jwt")


def test_hash_token_deterministic() -> None:
    assert hash_token("abc") == hash_token("abc")
    assert hash_token("abc") != hash_token("xyz")
