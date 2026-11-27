"""M5 contract: stage + activity + follow-up task on one deal (mobile reuse)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_deal_stage_activity_and_follow_up_task(
    client: TestClient, admin_token: str
) -> None:
    headers = {"Authorization": f"Bearer {admin_token}"}

    board_id = client.get("/api/v1/pipelines", headers=headers).json()["items"][0][
        "id"
    ]
    board = client.get(f"/api/v1/pipelines/{board_id}/board", headers=headers).json()
    open_stages = [s for s in board["stages"] if not s["is_won"] and not s["is_lost"]]
    won = next(s for s in board["stages"] if s["is_won"])
    assert open_stages, "seed must include open stages"
    deal = next(d for s in open_stages for d in s["deals"])
    deal_id = deal["id"]
    target = open_stages[-1] if open_stages[-1]["stage_id"] != deal["stage_id"] else open_stages[0]

    mid = client.patch(
        f"/api/v1/deals/{deal_id}/stage",
        headers=headers,
        json={"stage_id": target["stage_id"]},
    )
    assert mid.status_code == 200
    assert mid.json()["stage_id"] == target["stage_id"]

    blocked = client.patch(
        f"/api/v1/deals/{deal_id}/stage",
        headers=headers,
        json={"stage_id": won["stage_id"], "confirm_won_lost": False},
    )
    assert blocked.status_code == 400
    assert blocked.json()["error"]["code"] == "confirmation_required"

    activity = client.post(
        "/api/v1/activities",
        headers=headers,
        json={
            "activity_type": "call",
            "subject": "M5 mobile workflow call",
            "body": "Logged from contract test",
            "deal_id": deal_id,
        },
    )
    assert activity.status_code == 201
    assert activity.json()["deal_id"] == deal_id

    task = client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "title": "M5 follow-up from deal",
            "priority": "high",
            "deal_id": deal_id,
            "due_at": "2026-11-28T17:00:00Z",
        },
    )
    assert task.status_code == 201
    body = task.json()
    assert body["deal_id"] == deal_id
    assert body["status"] == "open"

    timeline = client.get(
        "/api/v1/activities",
        headers=headers,
        params={"deal_id": deal_id, "chronological": True},
    )
    assert timeline.status_code == 200
    subjects = [i["subject"] for i in timeline.json()["items"]]
    assert "M5 mobile workflow call" in subjects
