import time

from app.core.webhooks import (
    decrypt_secret,
    encrypt_secret,
    is_timestamp_fresh,
    sign_payload,
    verify_signature,
)


def test_valid_hmac_signature() -> None:
    body = b'{"title":"High CPU usage"}'
    sig = sign_payload("top-secret", body)
    assert verify_signature("top-secret", body, sig) is True
    assert verify_signature("top-secret", body, f"sha256={sig}") is True


def test_timestamped_hmac_and_replay_window() -> None:
    body = b'{"title":"Disk full"}'
    ts = str(int(time.time()))
    sig = sign_payload("secret", body, timestamp=ts)
    assert verify_signature("secret", body, sig, timestamp=ts) is True
    assert verify_signature("secret", body, sig, timestamp=str(int(ts) + 1)) is False
    assert is_timestamp_fresh(ts) is True
    assert is_timestamp_fresh(str(int(time.time()) - 900)) is False
    assert is_timestamp_fresh("not-a-number") is False


def test_encrypt_decrypt_secret_roundtrip() -> None:
    encrypted = encrypt_secret("whsec_live_123456")
    assert encrypted != "whsec_live_123456"
    assert decrypt_secret(encrypted) == "whsec_live_123456"
    assert decrypt_secret("corrupted-ciphertext") is None


def test_tampered_payload_or_secret_fails() -> None:
    body = b'{"title":"High CPU usage"}'
    sig = sign_payload("top-secret", body)
    assert verify_signature("top-secret", b'{"title":"Tampered"}', sig) is False
    assert verify_signature("wrong-secret", body, sig) is False
    assert verify_signature("top-secret", body, "") is False
