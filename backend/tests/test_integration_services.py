from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


def test_services_crud_and_public_status(client: TestClient) -> None:
    headers, data = register_and_auth(client, email="sre@status.dev", organization_name="Status Co")
    slug = data["user"]["organizations"][0]["slug"]

    created = client.post(
        "/api/v1/services",
        headers=headers,
        json={"name": "Checkout API", "tier": 1, "owner_team": "Payments"},
    )
    assert created.status_code == 201
    svc_id = created.json()["id"]

    # Update health to degraded
    upd = client.patch(f"/api/v1/services/{svc_id}", headers=headers, json={"health_status": "degraded"})
    assert upd.status_code == 200
    assert upd.json()["health_status"] == "degraded"

    # Unauthenticated public status page reflects degraded status
    pub = client.get(f"/api/v1/status/{slug}")
    assert pub.status_code == 200
    assert pub.json()["overall_status"] == "degraded"
    assert len(pub.json()["services"]) == 1

    # Delete service
    deleted = client.delete(f"/api/v1/services/{svc_id}", headers=headers)
    assert deleted.status_code == 204
