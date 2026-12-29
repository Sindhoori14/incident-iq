from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


def test_full_incident_lifecycle(client: TestClient) -> None:
    headers, _ = register_and_auth(client, email="inc@acme.dev", organization_name="Inc Org")

    svc = client.post("/api/v1/services", headers=headers, json={"name": "Billing API"})
    svc_id = svc.json()["id"]

    created = client.post(
        "/api/v1/incidents",
        headers=headers,
        json={"title": "Database connection pool exhausted", "severity": "SEV-3", "service_id": svc_id},
    )
    assert created.status_code == 201
    inc = created.json()
    inc_id = inc["id"]
    assert inc["incident_key"] == "INC-1001"
    assert inc["status"] == "investigating"

    # Acknowledge
    ack = client.post(f"/api/v1/incidents/{inc_id}/acknowledge", headers=headers)
    assert ack.status_code == 200
    assert ack.json()["acknowledged_at"] is not None

    # Escalate SEV-3 -> SEV-2
    esc = client.post(f"/api/v1/incidents/{inc_id}/escalate", headers=headers)
    assert esc.status_code == 200
    assert esc.json()["severity"] == "SEV-2"

    # Comment
    cmt = client.post(
        f"/api/v1/incidents/{inc_id}/timeline",
        headers=headers,
        json={"message": "Scaled read replicas to relieve pressure."},
    )
    assert cmt.status_code == 201

    # Transition to resolved
    res = client.post(
        f"/api/v1/incidents/{inc_id}/transition",
        headers=headers,
        json={"status": "resolved", "message": "Latency returned to baseline."},
    )
    assert res.status_code == 200
    assert res.json()["resolved_at"] is not None

    # Invalid transition resolved -> monitoring returns 422
    bad = client.post(
        f"/api/v1/incidents/{inc_id}/transition",
        headers=headers,
        json={"status": "monitoring"},
    )
    assert bad.status_code == 422

    # Timeline contains all events
    tl = client.get(f"/api/v1/incidents/{inc_id}/timeline", headers=headers)
    assert tl.status_code == 200
    assert len(tl.json()) >= 5

    # Filtered list and CSV export
    listed = client.get("/api/v1/incidents?severity=SEV-2&search=connection", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    csv_resp = client.get("/api/v1/incidents/export/csv", headers=headers)
    assert csv_resp.status_code == 200
    assert "INC-1001" in csv_resp.text
