import base64
import hashlib
import hmac
import time

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings

DEFAULT_MAX_SKEW_SECONDS = 300


def _fernet() -> Fernet:
    key_material = hashlib.sha256(get_settings().JWT_SECRET_KEY.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(key_material))


def encrypt_secret(raw_secret: str) -> str:
    """Encrypt a webhook signing secret for reversible server-side HMAC verification."""
    return _fernet().encrypt(raw_secret.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str | None:
    """Decrypt a stored webhook signing secret, returning None if decryption fails."""
    try:
        return _fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError):
        return None


def sign_payload(secret: str, raw_body: bytes, timestamp: str | None = None) -> str:
    """Compute hex HMAC-SHA256 signature over raw_body (or '<timestamp>.<raw_body>')."""
    message = f"{timestamp}.".encode() + raw_body if timestamp is not None else raw_body
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_signature(
    secret: str,
    raw_body: bytes,
    provided_signature: str,
    timestamp: str | None = None,
) -> bool:
    """Verify webhook signature in constant time, accepting optional sha256= prefix."""
    if not provided_signature:
        return False
    normalized = provided_signature.strip()
    if normalized.lower().startswith("sha256="):
        normalized = normalized[7:]
    expected = sign_payload(secret, raw_body, timestamp=timestamp)
    return hmac.compare_digest(expected, normalized.lower())


def is_timestamp_fresh(
    timestamp_header: str,
    *,
    max_skew_seconds: int = DEFAULT_MAX_SKEW_SECONDS,
    now_epoch: float | None = None,
) -> bool:
    """Return True if unix-epoch timestamp header is within max_skew_seconds of now."""
    try:
        ts = float(timestamp_header.strip())
    except (ValueError, AttributeError):
        return False
    current = time.time() if now_epoch is None else now_epoch
    return abs(current - ts) <= max_skew_seconds
