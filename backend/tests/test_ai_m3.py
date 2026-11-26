"""Milestone 3: Demo AI, Next-best-action prioritization, AI auth."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.ai.demo import DemoAIProvider
from app.ai.base import AIRequest
from app.ai.inbox import (
    InboxItem,
    prioritize_items,
    reason_lead_no_next_step,
    reason_overdue_task,
    reason_stale_deal,
)


@pytest.mark.asyncio
async def test_demo_lead_brief_uses_authorized_context() -> None:
    provider = DemoAIProvider()
    lead_id = str(uuid4())
    activity_id = str(uuid4())
    res = await provider.lead_brief(
        AIRequest(
            input={
                "context": {
                    "lead": {
                        "id": lead_id,
                        "title": "Pilot integration",
                        "notes": "Budget tentatively approved",
                    },
                    "activities": [
                        {
                            "id": activity_id,
                            "activity_type": "call",
                            "subject": "Discovery call",
                            "body": "Discussed timeline",
                        }
                    ],
                }
            },
            context_ids=[],
        )
    )
    assert res.result["provider"] == "demo"
    assert "Pilot integration" in res.result["summary"]
    assert "Budget tentatively approved" in res.result["summary"]
    assert any("Discovery call" in p for p in res.result["key_points"])
    assert res.sources[0].id == lead_id
    assert res.requires_confirmation is False


@pytest.mark.asyncio
async def test_demo_follow_up_draft_never_auto_sent() -> None:
    provider = DemoAIProvider()
    res = await provider.follow_up_draft(
        AIRequest(
            input={
                "objective": "schedule demo",
                "contact_name": "Ava",
                "context": {
                    "lead": {"id": str(uuid4()), "title": "Website redesign", "notes": ""}
                },
            }
        )
    )
    assert res.requires_confirmation is True
    assert res.result["auto_sent"] is False
    assert "schedule demo" in res.result["body"]
    assert "never auto-sent" in res.explanation.lower()


@pytest.mark.asyncio
async def test_demo_next_actions_accepts_rule_items() -> None:
    provider = DemoAIProvider()
    items = [
        {
            "id": "overdue-1",
            "kind": "overdue_task",
            "title": "Call back",
            "priority": "high",
            "reason": 'Task "Call back" was due 2 day(s) ago and remains incomplete.',
            "suggested_action": "create_task",
        }
    ]
    res = await provider.next_actions(AIRequest(input={"items": items}))
    assert res.result["items"] == items
    assert res.requires_confirmation is True


def test_inbox_reason_helpers_explain_why() -> None:
    now = datetime(2026, 11, 26, tzinfo=UTC)
    overdue = reason_overdue_task(
        title="Call Acme",
        due_at=now - timedelta(days=2),
        now=now,
    )
    assert "Call Acme" in overdue
    assert "2 day" in overdue
    assert "incomplete" in overdue

    stale = reason_stale_deal(
        name="Ops Suite",
        stage_name="Proposal",
        days_inactive=14,
    )
    assert "Ops Suite" in stale
    assert "Proposal" in stale
    assert "14+" in stale

    no_step = reason_lead_no_next_step(title="Inbound lead")
    assert "Inbound lead" in no_step
    assert "no open task" in no_step


def test_inbox_prioritize_orders_kinds() -> None:
    items = [
        InboxItem(
            id="l1",
            kind="lead_no_next_step",
            title="Z lead",
            priority="medium",
            reason="no step",
        ),
        InboxItem(
            id="d1",
            kind="stale_deal",
            title="Deal",
            priority="medium",
            reason="stale",
        ),
        InboxItem(
            id="t1",
            kind="overdue_task",
            title="Task",
            priority="high",
            reason="overdue",
            score=20,
        ),
        InboxItem(
            id="t2",
            kind="overdue_task",
            title="Earlier task",
            priority="medium",
            reason="overdue",
            score=5,
        ),
    ]
    ranked = prioritize_items(items)
    assert [i.id for i in ranked] == ["t1", "t2", "d1", "l1"]
    assert all(i.reason for i in ranked)


def test_ai_endpoints_require_auth(client: TestClient) -> None:
    for path in ("/lead-brief", "/follow-up-draft", "/next-actions"):
        res = client.post(f"/api/v1/ai{path}", json={"input": {}})
        assert res.status_code == 401, path
        assert res.json()["error"]["code"] == "unauthorized"


def test_lead_brief_and_follow_up_auth_scoped(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    leads = client.get(
        "/api/v1/leads",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert leads.status_code == 200
    lead_id = leads.json()["items"][0]["id"]

    brief = client.post(
        "/api/v1/ai/lead-brief",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"input": {"lead_id": lead_id}, "context_ids": [lead_id]},
    )
    assert brief.status_code == 200, brief.text
    body = brief.json()
    assert "summary" in body["result"]
    assert body["result"]["provider"] in {"demo", "ollama", "demo-fallback", "ollama-fallback"}

    draft = client.post(
        "/api/v1/ai/follow-up-draft",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "input": {"lead_id": lead_id, "objective": "book a call"},
            "context_ids": [lead_id],
        },
    )
    assert draft.status_code == 200, draft.text
    draft_body = draft.json()
    assert draft_body["requires_confirmation"] is True
    assert draft_body["result"]["auto_sent"] is False
    assert "body" in draft_body["result"]

    # Cross-tenant: other org must not read Acme lead
    denied = client.post(
        "/api/v1/ai/lead-brief",
        headers={"Authorization": f"Bearer {other_token}"},
        json={"input": {"lead_id": lead_id}},
    )
    assert denied.status_code == 404


def test_next_actions_inbox_reasons_and_create_task(
    client: TestClient,
    admin_token: str,
) -> None:
    headers = {"Authorization": f"Bearer {admin_token}"}
    res = client.post("/api/v1/ai/next-actions", headers=headers, json={"input": {}})
    assert res.status_code == 200, res.text
    payload = res.json()
    items = payload["result"]["items"]
    assert isinstance(items, list)
    assert len(items) >= 1
    kinds = {item["kind"] for item in items}
    assert kinds & {"overdue_task", "stale_deal", "lead_no_next_step"}
    for item in items:
        assert item["reason"]
        assert item["suggested_action"] == "create_task"
        assert item["kind"] in {
            "overdue_task",
            "stale_deal",
            "lead_no_next_step",
        }

    # Ranking: first overdue (if any) before lead_no_next_step
    kind_order = ["overdue_task", "stale_deal", "lead_no_next_step"]
    positions = [kind_order.index(i["kind"]) for i in items]
    assert positions == sorted(positions)

    # Create task from an inbox item (never auto-created by AI)
    target = next(
        (i for i in items if i.get("lead_id") or i.get("deal_id")),
        items[0],
    )
    create = client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "title": f"From inbox: {target['title'][:80]}",
            "description": target["reason"],
            "priority": target.get("priority") or "medium",
            "lead_id": target.get("lead_id"),
            "deal_id": target.get("deal_id"),
            "contact_id": target.get("contact_id"),
        },
    )
    assert create.status_code == 201, create.text
    assert create.json()["title"].startswith("From inbox:")
