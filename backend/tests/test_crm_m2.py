"""Milestone 2: CRUD, tenant isolation, pipeline stage changes."""

from __future__ import annotations

from decimal import Decimal

from fastapi.testclient import TestClient


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_company_contact_crud(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    created = client.post(
        "/api/v1/companies",
        headers=_auth(admin_token),
        json={
            "name": "M2 Test Co",
            "domain": "m2test.example",
            "industry": "Testing",
        },
    )
    assert created.status_code == 201, created.text
    company = created.json()
    company_id = company["id"]

    contact_res = client.post(
        "/api/v1/contacts",
        headers=_auth(admin_token),
        json={
            "first_name": "Casey",
            "last_name": "Tester",
            "email": "casey.tester@example.com",
            "phone": "+1-555-1000",
            "company_id": company_id,
            "title": "QA",
        },
    )
    assert contact_res.status_code == 201, contact_res.text
    contact = contact_res.json()
    contact_id = contact["id"]
    assert contact["company_id"] == company_id

    patched = client.patch(
        f"/api/v1/contacts/{contact_id}",
        headers=_auth(admin_token),
        json={"title": "Lead QA"},
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Lead QA"

    # Tenant isolation: other org cannot see company or contact
    assert (
        client.get(
            f"/api/v1/companies/{company_id}",
            headers=_auth(other_token),
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/contacts/{contact_id}",
            headers=_auth(other_token),
        ).status_code
        == 404
    )

    archived = client.delete(
        f"/api/v1/contacts/{contact_id}",
        headers=_auth(admin_token),
    )
    assert archived.status_code == 200
    assert archived.json()["archived"] is True


def test_leads_crud_and_filter(client: TestClient, admin_token: str) -> None:
    created = client.post(
        "/api/v1/leads",
        headers=_auth(admin_token),
        json={
            "title": "M2 Filter Lead",
            "status": "new",
            "notes": "Created in M2 tests",
        },
    )
    assert created.status_code == 201, created.text
    lead_id = created.json()["id"]

    listed = client.get(
        "/api/v1/leads",
        headers=_auth(admin_token),
        params={"status": "new", "search": "M2 Filter"},
    )
    assert listed.status_code == 200
    body = listed.json()
    assert body["total"] >= 1
    assert any(item["id"] == lead_id for item in body["items"])

    updated = client.patch(
        f"/api/v1/leads/{lead_id}",
        headers=_auth(admin_token),
        json={"status": "contacted"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "contacted"


def test_deal_stage_change_updates_pipeline_totals(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    pipelines = client.get("/api/v1/pipelines", headers=_auth(admin_token))
    assert pipelines.status_code == 200, pipelines.text
    items = pipelines.json()["items"]
    assert items, "Expected seeded default pipeline"
    pipeline = items[0]
    pipeline_id = pipeline["id"]
    stages = sorted(pipeline["stages"], key=lambda s: s["position"])
    new_stage = next(s for s in stages if s["name"] == "New")
    proposal = next(s for s in stages if s["name"] == "Proposal")
    won = next(s for s in stages if s["is_won"])
    lost = next(s for s in stages if s["is_lost"])

    deal_res = client.post(
        "/api/v1/deals",
        headers=_auth(admin_token),
        json={
            "name": "M2 Pipeline Deal",
            "pipeline_id": pipeline_id,
            "stage_id": new_stage["id"],
            "amount": "15000.00",
            "currency": "USD",
        },
    )
    assert deal_res.status_code == 201, deal_res.text
    deal = deal_res.json()
    deal_id = deal["id"]

    board_before = client.get(
        f"/api/v1/pipelines/{pipeline_id}/board",
        headers=_auth(admin_token),
    )
    assert board_before.status_code == 200
    before = board_before.json()
    open_before = Decimal(str(before["open_pipeline_value"]))
    won_before = Decimal(str(before["won_total"]))

    # Intermediate stage move — no confirmation required
    moved = client.patch(
        f"/api/v1/deals/{deal_id}/stage",
        headers=_auth(admin_token),
        json={"stage_id": proposal["id"]},
    )
    assert moved.status_code == 200
    assert moved.json()["stage_id"] == proposal["id"]
    assert moved.json()["probability"] == proposal["probability"]

    # Won/Lost without confirmation is rejected
    unconfirmed = client.patch(
        f"/api/v1/deals/{deal_id}/stage",
        headers=_auth(admin_token),
        json={"stage_id": won["id"], "confirm_won_lost": False},
    )
    assert unconfirmed.status_code == 400
    assert unconfirmed.json()["error"]["code"] == "confirmation_required"

    confirmed = client.patch(
        f"/api/v1/deals/{deal_id}/stage",
        headers=_auth(admin_token),
        json={
            "stage_id": won["id"],
            "confirm_won_lost": True,
            "won_reason": "Signed annual contract",
        },
    )
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["stage_id"] == won["id"]
    assert confirmed.json()["won_reason"] == "Signed annual contract"

    board_after = client.get(
        f"/api/v1/pipelines/{pipeline_id}/board",
        headers=_auth(admin_token),
    )
    assert board_after.status_code == 200
    after = board_after.json()
    open_after = Decimal(str(after["open_pipeline_value"]))
    won_after = Decimal(str(after["won_total"]))
    assert won_after == won_before + Decimal("15000.00")
    assert open_after == open_before - Decimal("15000.00")

    # Cross-tenant cannot read deal
    assert (
        client.get(
            f"/api/v1/deals/{deal_id}",
            headers=_auth(other_token),
        ).status_code
        == 404
    )

    # Lost confirmation path also works
    lost_deal = client.post(
        "/api/v1/deals",
        headers=_auth(admin_token),
        json={
            "name": "M2 Lost Deal",
            "pipeline_id": pipeline_id,
            "stage_id": new_stage["id"],
            "amount": "500.00",
        },
    ).json()
    lost_move = client.patch(
        f"/api/v1/deals/{lost_deal['id']}/stage",
        headers=_auth(admin_token),
        json={
            "stage_id": lost["id"],
            "confirm_won_lost": True,
            "lost_reason": "Budget cut",
        },
    )
    assert lost_move.status_code == 200
    assert lost_move.json()["lost_reason"] == "Budget cut"


def test_activities_timeline_chronological(
    client: TestClient,
    admin_token: str,
) -> None:
    contact = client.get("/api/v1/contacts", headers=_auth(admin_token)).json()[
        "items"
    ][0]
    contact_id = contact["id"]

    older = client.post(
        "/api/v1/activities",
        headers=_auth(admin_token),
        json={
            "activity_type": "note",
            "subject": "Earlier note",
            "body": "First",
            "contact_id": contact_id,
            "occurred_at": "2024-01-01T10:00:00Z",
        },
    )
    assert older.status_code == 201, older.text

    newer = client.post(
        "/api/v1/activities",
        headers=_auth(admin_token),
        json={
            "activity_type": "call",
            "subject": "Later call",
            "body": "Second",
            "contact_id": contact_id,
            "occurred_at": "2024-06-01T10:00:00Z",
        },
    )
    assert newer.status_code == 201, newer.text

    timeline = client.get(
        "/api/v1/activities",
        headers=_auth(admin_token),
        params={"contact_id": contact_id, "chronological": True, "page_size": 100},
    )
    assert timeline.status_code == 200
    items = timeline.json()["items"]
    assert len(items) >= 2
    occurred = [i["occurred_at"] for i in items]
    assert occurred == sorted(occurred)


def test_tasks_create_and_list(client: TestClient, admin_token: str) -> None:
    created = client.post(
        "/api/v1/tasks",
        headers=_auth(admin_token),
        json={
            "title": "M2 follow-up call",
            "priority": "high",
            "description": "Call the prospect",
        },
    )
    assert created.status_code == 201, created.text
    task_id = created.json()["id"]

    listed = client.get(
        "/api/v1/tasks",
        headers=_auth(admin_token),
        params={"status": "open"},
    )
    assert listed.status_code == 200
    assert any(item["id"] == task_id for item in listed.json()["items"])

    done = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=_auth(admin_token),
        json={"status": "completed"},
    )
    assert done.status_code == 200
    assert done.json()["status"] == "completed"
    assert done.json()["completed_at"] is not None
