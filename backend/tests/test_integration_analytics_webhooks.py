from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


def test_analytics_and_webhook_ingestion(client: TestClient) -> None:
    headers, _ = register_and_auth(client, email="metrics@acme.dev", organization_name="Metrics Org")

    # Create webhook endpoint
    hook = client.post("/api/v1/webhooks", headers=headers, json={"name": "Prometheus Alerts"})
    assert hook.status_code == 201
    ingest_token = hook.json()["ingest_token"]

    # Trigger alert via unauthenticated ingest route
    alert = client.post(
        f"/api/v1/webhooks/ingest/{ingest_token}",
        json={"title": "High CPU on worker-01", "severity": "SEV-1", "source": "prometheus"},
    )
    assert alert.status_code == 201
    assert alert.json()["source"] == "prometheus"

    # Analytics reflects created incident
    ov = client.get("/api/v1/analytics/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["total_incidents"] == 1
    assert ov.json()["active_incidents"] == 1

    trends = client.get("/api/v1/analytics/trends?days=7", headers=headers)
    assert trends.status_code == 200
    assert len(trends.json()) == 7
