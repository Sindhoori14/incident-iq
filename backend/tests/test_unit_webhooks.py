from app.core.webhooks import sign_payload, verify_signature


def test_valid_hmac_signature() -> None:
    body = b'{"title":"High CPU usage"}'
    sig = sign_payload("top-secret", body)
    assert verify_signature("top-secret", body, sig) is True
    assert verify_signature("top-secret", body, f"sha256={sig}") is True


def test_tampered_payload_or_secret_fails() -> None:
    body = b'{"title":"High CPU usage"}'
    sig = sign_payload("top-secret", body)
    assert verify_signature("top-secret", b'{"title":"Tampered"}', sig) is False
    assert verify_signature("wrong-secret", body, sig) is False
    assert verify_signature("top-secret", body, "") is False
