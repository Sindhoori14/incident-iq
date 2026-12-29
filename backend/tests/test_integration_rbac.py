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


def test_admin_cannot_escalate_to_owner_or_remove_owner(client: TestClient) -> None:
    owner_headers, _ = register_and_auth(client, email="boss@sec.dev", organization_name="Sec Org")
    owner_members = client.get("/api/v1/organizations/members", headers=owner_headers).json()
    owner_member_id = owner_members[0]["id"]

    inv = client.post(
        "/api/v1/organizations/members",
        headers=owner_headers,
        json={
            "email": "admin@sec.dev",
            "full_name": "Org Admin",
            "role": "admin",
            "temporary_password": "AdminPassword123!",
        },
    )
    assert inv.status_code == 201
    admin_member_id = inv.json()["id"]

    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@sec.dev", "password": "AdminPassword123!"},
    ).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_tok}"}

    # Admin cannot self-promote to owner
    esc = client.patch(
        f"/api/v1/organizations/members/{admin_member_id}",
        headers=admin_headers,
        json={"role": "owner"},
    )
    assert esc.status_code == 403

    # Admin cannot remove owner
    rm = client.delete(
        f"/api/v1/organizations/members/{owner_member_id}",
        headers=admin_headers,
    )
    assert rm.status_code == 403


def test_cross_org_assignee_and_oncall_blocked(client: TestClient) -> None:
    h1, _ = register_and_auth(client, email="a@one.dev", organization_name="One")
    _h2, d2 = register_and_auth(client, email="b@two.dev", organization_name="Two")
    org2_user_id = d2["user"]["id"]

    inc = client.post(
        "/api/v1/incidents",
        headers=h1,
        json={"title": "Test cross org", "severity": "SEV-3", "assignee_id": org2_user_id},
    )
    assert inc.status_code == 404

    sched = client.post(
        "/api/v1/oncall",
        headers=h1,
        json={"name": "Leak attempt", "rotation_hours": 24, "member_user_ids": [org2_user_id]},
    )
    assert sched.status_code == 404
