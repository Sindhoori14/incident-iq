from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


def test_audit_events_recorded_and_isolated_by_org(client: TestClient) -> None:
    h1, _ = register_and_auth(client, email="aud1@one.dev", organization_name="Audit One")
    h2, _ = register_and_auth(client, email="aud2@two.dev", organization_name="Audit Two")

    # Org 1 performs audited mutations
    svc = client.post("/api/v1/services", headers=h1, json={"name": "Payments API"})
    assert svc.status_code == 201
    inc = client.post(
        "/api/v1/incidents",
        headers=h1,
        json={"title": "Elevated error rate", "severity": "SEV-2", "service_id": svc.json()["id"]},
    )
    assert inc.status_code == 201
    client.post(
        f"/api/v1/incidents/{inc.json()['id']}/transition",
        headers=h1,
        json={"status": "resolved"},
    )
    client.post("/api/v1/webhooks", headers=h1, json={"name": "Datadog Hook"})

    logs_1 = client.get("/api/v1/audit-logs", headers=h1)
    assert logs_1.status_code == 200
    actions = {entry["action"] for entry in logs_1.json()}
    assert {"service.created", "incident.created", "incident.transitioned", "webhook.created"}.issubset(actions)

    # Org 2 must not see Org 1 audit events
    logs_2 = client.get("/api/v1/audit-logs", headers=h2)
    assert logs_2.status_code == 200
    assert logs_2.json() == []

    # Action filter works
    filtered = client.get("/api/v1/audit-logs?action=incident.", headers=h1)
    assert filtered.status_code == 200
    assert all(e["action"].startswith("incident.") for e in filtered.json())

    # Audit endpoint is read-only for mutations (no PUT/DELETE/POST)
    assert client.delete("/api/v1/audit-logs", headers=h1).status_code == 405
