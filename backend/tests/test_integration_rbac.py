from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


def test_viewer_cannot_mutate_and_orgs_are_isolated(client: TestClient) -> None:
    owner_headers, _ = register_and_auth(client, email="owner@org1.dev", organization_name="Org One")
    other_headers, _ = register_and_auth(client, email="owner@org2.dev", organization_name="Org Two")

    # Owner invites viewer
    invite = client.post(
        "/api/v1/organizations/members",
        headers=owner_headers,
        json={
            "email": "viewer@org1.dev",
            "full_name": "Viewer User",
            "role": "viewer",
            "temporary_password": "ViewerPass123!",
        },
    )
    assert invite.status_code == 201

    v_login = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@org1.dev", "password": "ViewerPass123!"},
    )
    viewer_headers = {"Authorization": f"Bearer {v_login.json()['access_token']}"}

    # Viewer cannot create service
    svc_deny = client.post("/api/v1/services", headers=viewer_headers, json={"name": "Forbidden"})
    assert svc_deny.status_code == 403

    # Viewer cannot read audit logs
    audit_deny = client.get("/api/v1/audit-logs", headers=viewer_headers)
    assert audit_deny.status_code == 403

    # Owner creates service
    svc = client.post("/api/v1/services", headers=owner_headers, json={"name": "Core API"})
    assert svc.status_code == 201
    svc_id = svc.json()["id"]

    # Org Two cannot access Org One service
    cross = client.get(f"/api/v1/services/{svc_id}", headers=other_headers)
    assert cross.status_code == 404
