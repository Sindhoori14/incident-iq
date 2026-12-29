import hashlib
import hmac


def sign_payload(secret: str, raw_body: bytes) -> str:
    """Compute hex HMAC-SHA256 signature for an arbitrary webhook payload."""
    return hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


def verify_signature(secret: str, raw_body: bytes, provided_signature: str) -> bool:
    """Verify webhook signature in constant time, accepting optional sha256= prefix."""
    if not provided_signature:
        return False
    normalized = provided_signature.strip()
    if normalized.lower().startswith("sha256="):
        normalized = normalized[7:]
    expected = sign_payload(secret, raw_body)
    return hmac.compare_digest(expected, normalized.lower())
