from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_register_login_refresh_logout(client: TestClient) -> None:
    headers, data = register_and_auth(client, email="alice@acme.dev", organization_name="Acme Dev")
    assert data["user"]["email"] == "alice@acme.dev"
    assert len(data["user"]["organizations"]) == 1

    # Duplicate email returns 409
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@acme.dev",
            "full_name": "Alice Dup",
            "password": "StrongPass123!",
            "organization_name": "Other Org",
        },
    )
    assert dup.status_code == 409

    # Login works
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@acme.dev", "password": "StrongPass123!"},
    )
    assert login_resp.status_code == 200
    refresh_token = login_resp.json()["refresh_token"]

    # Refresh rotates token
    ref_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert ref_resp.status_code == 200
    new_refresh = ref_resp.json()["refresh_token"]

    # Old refresh is now revoked
    old_ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert old_ref.status_code == 401

    # Logout revokes new refresh token
    out = client.post("/api/v1/auth/logout", json={"refresh_token": new_refresh})
    assert out.status_code == 204
    after = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert after.status_code == 401

    # Profile read & update
    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    upd = client.patch("/api/v1/users/me", headers=headers, json={"job_title": "Principal SRE"})
    assert upd.status_code == 200
    assert upd.json()["job_title"] == "Principal SRE"

    # Change password
    cp = client.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        json={"current_password": "StrongPass123!", "new_password": "NewStrongPass456!"},
    )
    assert cp.status_code == 200
    relogin = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@acme.dev", "password": "NewStrongPass456!"},
    )
    assert relogin.status_code == 200
