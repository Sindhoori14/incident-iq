from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


def test_oncall_and_postmortem_workflows(client: TestClient) -> None:
    headers, data = register_and_auth(client, email="ops@acme.dev", organization_name="Ops Org")
    user_id = data["user"]["id"]

    # On-call schedule
    sched = client.post(
        "/api/v1/oncall",
        headers=headers,
        json={"name": "Primary SRE", "rotation_hours": 168, "member_user_ids": [user_id]},
    )
    assert sched.status_code == 201
    assert sched.json()["current_oncall"]["user_id"] == user_id

    # Incident + Postmortem
    inc = client.post(
        "/api/v1/incidents",
        headers=headers,
        json={"title": "Queue worker deadlock", "severity": "SEV-2"},
    )
    inc_id = inc.json()["id"]

    pm = client.post(
        "/api/v1/postmortems",
        headers=headers,
        json={
            "incident_id": inc_id,
            "title": "Postmortem: Queue Worker Deadlock",
            "root_cause": "Lock ordering inversion.",
            "published": True,
        },
    )
    assert pm.status_code == 201
    pm_id = pm.json()["id"]

    # Add & complete action item
    ai = client.post(
        f"/api/v1/postmortems/{pm_id}/action-items",
        headers=headers,
        json={"title": "Add lock timeout safeguard"},
    )
    assert ai.status_code == 201
    ai_id = ai.json()["id"]

    done = client.patch(
        f"/api/v1/postmortems/{pm_id}/action-items/{ai_id}",
        headers=headers,
        json={"completed": True},
    )
    assert done.status_code == 200
    assert done.json()["completed"] is True
