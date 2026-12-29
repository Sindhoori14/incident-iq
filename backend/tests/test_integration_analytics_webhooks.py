import json
import time

from app.core.webhooks import sign_payload
from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


def test_analytics_and_signed_webhook_ingestion(client: TestClient) -> None:
    headers, _ = register_and_auth(client, email="metrics@acme.dev", organization_name="Metrics Org")

    hook = client.post("/api/v1/webhooks", headers=headers, json={"name": "Prometheus Alerts"})
    assert hook.status_code == 201
    ingest_token = hook.json()["ingest_token"]
    signing_secret = hook.json()["signing_secret"]

    body_bytes = json.dumps({
        "title": "High CPU on worker-01",
        "severity": "SEV-1",
        "source": "prometheus",
    }).encode("utf-8")

    # Missing signature headers must be rejected
    missing = client.post(
        f"/api/v1/webhooks/ingest/{ingest_token}",
        content=body_bytes,
        headers={"Content-Type": "application/json"},
    )
    assert missing.status_code == 401

    # Invalid signature must be rejected
    ts = str(int(time.time()))
    bad = client.post(
        f"/api/v1/webhooks/ingest/{ingest_token}",
        content=body_bytes,
        headers={
            "Content-Type": "application/json",
            "X-Webhook-Timestamp": ts,
            "X-Webhook-Signature": "deadbeef",
        },
    )
    assert bad.status_code == 401

    # Stale timestamp must be rejected (replay protection)
    stale_ts = str(int(time.time()) - 600)
    stale_sig = sign_payload(signing_secret, body_bytes, timestamp=stale_ts)
    stale = client.post(
        f"/api/v1/webhooks/ingest/{ingest_token}",
        content=body_bytes,
        headers={
            "Content-Type": "application/json",
            "X-Webhook-Timestamp": stale_ts,
            "X-Webhook-Signature": stale_sig,
        },
    )
    assert stale.status_code == 401

    # Valid signature succeeds
    valid_sig = sign_payload(signing_secret, body_bytes, timestamp=ts)
    alert = client.post(
        f"/api/v1/webhooks/ingest/{ingest_token}",
        content=body_bytes,
        headers={
            "Content-Type": "application/json",
            "X-Webhook-Timestamp": ts,
            "X-Webhook-Signature": f"sha256={valid_sig}",
        },
    )
    assert alert.status_code == 201
    assert alert.json()["source"] == "prometheus"

    ov = client.get("/api/v1/analytics/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["total_incidents"] == 1
    assert ov.json()["active_incidents"] == 1

    trends = client.get("/api/v1/analytics/trends?days=7", headers=headers)
    assert trends.status_code == 200
    assert len(trends.json()) == 7
