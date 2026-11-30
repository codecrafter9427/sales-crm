"""M7: Sales Rep ownership on mutations + lead/deal audit history."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _admin_owned_deal(client: TestClient, admin_token: str) -> tuple[str, str, str]:
    pipelines = client.get("/api/v1/pipelines", headers=_auth(admin_token)).json()
    pipeline = pipelines["items"][0]
    stage = next(s for s in pipeline["stages"] if not s["is_won"] and not s["is_lost"])
    created = client.post(
        "/api/v1/deals",
        headers=_auth(admin_token),
        json={
            "name": "M7 Authz Deal",
            "pipeline_id": pipeline["id"],
            "stage_id": stage["id"],
            "amount": "900.00",
        },
    )
    assert created.status_code == 201, created.text
    deal = created.json()
    return deal["id"], pipeline["id"], stage["id"]


def _admin_owned_lead(client: TestClient, admin_token: str) -> str:
    created = client.post(
        "/api/v1/leads",
        headers=_auth(admin_token),
        json={"title": "M7 Authz Lead", "status": "new", "notes": "admin owned"},
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_rep_cannot_patch_or_stage_or_archive_others_deal(
    client: TestClient,
    admin_token: str,
    rep_token: str,
) -> None:
    deal_id, _pipeline_id, stage_id = _admin_owned_deal(client, admin_token)
    pipelines = client.get("/api/v1/pipelines", headers=_auth(admin_token)).json()
    other_stage = next(
        s
        for s in pipelines["items"][0]["stages"]
        if s["id"] != stage_id and not s["is_won"] and not s["is_lost"]
    )

    patched = client.patch(
        f"/api/v1/deals/{deal_id}",
        headers=_auth(rep_token),
        json={"name": "Hijacked"},
    )
    assert patched.status_code == 404

    staged = client.patch(
        f"/api/v1/deals/{deal_id}/stage",
        headers=_auth(rep_token),
        json={"stage_id": other_stage["id"]},
    )
    assert staged.status_code == 404

    archived = client.delete(
        f"/api/v1/deals/{deal_id}",
        headers=_auth(rep_token),
    )
    assert archived.status_code == 404

    # Admin can still mutate
    ok = client.patch(
        f"/api/v1/deals/{deal_id}",
        headers=_auth(admin_token),
        json={"name": "M7 Authz Deal Updated"},
    )
    assert ok.status_code == 200
    assert ok.json()["name"] == "M7 Authz Deal Updated"


def test_rep_cannot_mutate_others_lead_or_log_activity(
    client: TestClient,
    admin_token: str,
    rep_token: str,
) -> None:
    lead_id = _admin_owned_lead(client, admin_token)
    deal_id, _, _ = _admin_owned_deal(client, admin_token)

    patched = client.patch(
        f"/api/v1/leads/{lead_id}",
        headers=_auth(rep_token),
        json={"status": "contacted"},
    )
    assert patched.status_code == 404

    archived = client.delete(
        f"/api/v1/leads/{lead_id}",
        headers=_auth(rep_token),
    )
    assert archived.status_code == 404

    activity = client.post(
        "/api/v1/activities",
        headers=_auth(rep_token),
        json={
            "activity_type": "note",
            "subject": "Should fail",
            "deal_id": deal_id,
        },
    )
    assert activity.status_code == 404


def test_lead_update_and_deal_stage_write_audit(
    client: TestClient,
    admin_token: str,
) -> None:
    lead_id = _admin_owned_lead(client, admin_token)
    updated = client.patch(
        f"/api/v1/leads/{lead_id}",
        headers=_auth(admin_token),
        json={"status": "qualified", "notes": "M7 audited note"},
    )
    assert updated.status_code == 200

    lead_audit = client.get(
        "/api/v1/audit",
        headers=_auth(admin_token),
        params={"entity_type": "lead", "entity_id": lead_id, "action": "update"},
    )
    assert lead_audit.status_code == 200
    assert lead_audit.json()["total"] >= 1
    assert any("status" in (i["summary"] or "") for i in lead_audit.json()["items"])

    deal_id, _, stage_id = _admin_owned_deal(client, admin_token)
    pipelines = client.get("/api/v1/pipelines", headers=_auth(admin_token)).json()
    target = next(
        s
        for s in pipelines["items"][0]["stages"]
        if s["id"] != stage_id and not s["is_won"] and not s["is_lost"]
    )
    staged = client.patch(
        f"/api/v1/deals/{deal_id}/stage",
        headers=_auth(admin_token),
        json={"stage_id": target["id"]},
    )
    assert staged.status_code == 200

    field = client.patch(
        f"/api/v1/deals/{deal_id}",
        headers=_auth(admin_token),
        json={"amount": "1200.00"},
    )
    assert field.status_code == 200

    archived = client.delete(f"/api/v1/deals/{deal_id}", headers=_auth(admin_token))
    assert archived.status_code == 200
    assert archived.json()["archived"] is True

    deal_audit = client.get(
        "/api/v1/audit",
        headers=_auth(admin_token),
        params={"entity_type": "deal", "entity_id": deal_id},
    )
    assert deal_audit.status_code == 200
    actions = {i["action"] for i in deal_audit.json()["items"]}
    assert "stage_change" in actions
    assert "update" in actions
    assert "archive" in actions


def test_stage_change_still_updates_pipeline_totals(
    client: TestClient,
    admin_token: str,
) -> None:
    """Regression: Won confirmation still moves open → won totals."""
    from decimal import Decimal

    pipelines = client.get("/api/v1/pipelines", headers=_auth(admin_token)).json()
    pipeline = pipelines["items"][0]
    pipeline_id = pipeline["id"]
    stages = sorted(pipeline["stages"], key=lambda s: s["position"])
    new_stage = next(s for s in stages if s["name"] == "New")
    won = next(s for s in stages if s["is_won"])

    deal = client.post(
        "/api/v1/deals",
        headers=_auth(admin_token),
        json={
            "name": "M7 Pipeline Regression",
            "pipeline_id": pipeline_id,
            "stage_id": new_stage["id"],
            "amount": "2500.00",
        },
    ).json()

    before = client.get(
        f"/api/v1/pipelines/{pipeline_id}/board",
        headers=_auth(admin_token),
    ).json()
    won_before = Decimal(str(before["won_total"]))
    open_before = Decimal(str(before["open_pipeline_value"]))

    moved = client.patch(
        f"/api/v1/deals/{deal['id']}/stage",
        headers=_auth(admin_token),
        json={
            "stage_id": won["id"],
            "confirm_won_lost": True,
            "won_reason": "M7 regression win",
        },
    )
    assert moved.status_code == 200

    after = client.get(
        f"/api/v1/pipelines/{pipeline_id}/board",
        headers=_auth(admin_token),
    ).json()
    assert Decimal(str(after["won_total"])) == won_before + Decimal("2500.00")
    assert Decimal(str(after["open_pipeline_value"])) == open_before - Decimal(
        "2500.00"
    )


def test_health_reports_m7_version(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["version"] == "0.7.0-m7"
    assert "X-Request-ID" in health.headers
