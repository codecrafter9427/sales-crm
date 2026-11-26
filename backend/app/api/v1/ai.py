"""AI endpoints — lead brief, follow-up draft, Next-best-action Inbox."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import get_ai_provider
from app.ai.base import AIProvider, AIRequest, AIResponse
from app.ai.inbox import DEFAULT_STALE_DAYS, build_next_actions
from app.api.v1.org_helpers import get_org_lead
from app.core.db import get_db
from app.core.deps import AuthContext, get_current_user
from app.core.errors import ApiError
from app.models import Activity, Lead, UserRole

router = APIRouter()


def provider_dep() -> AIProvider:
    return get_ai_provider()


def _resolve_lead_id(body: AIRequest) -> UUID:
    raw = body.input.get("lead_id")
    if raw:
        try:
            return UUID(str(raw))
        except (TypeError, ValueError) as exc:
            raise ApiError(
                status_code=400,
                code="invalid_lead_id",
                message="input.lead_id must be a UUID",
            ) from exc
    if body.context_ids:
        return body.context_ids[0]
    raise ApiError(
        status_code=400,
        code="lead_id_required",
        message="Provide input.lead_id or context_ids[0]",
    )


def _assert_lead_visible(lead: Lead, auth: AuthContext) -> None:
    if auth.role == UserRole.SALES_REP.value and lead.owner_user_id != auth.user_id:
        raise ApiError(
            status_code=404,
            code="not_found",
            message="Lead not found",
        )


def _lead_activity_context(
    db: Session, lead: Lead, auth: AuthContext, limit: int = 12
) -> dict[str, Any]:
    rows = db.scalars(
        select(Activity)
        .where(
            Activity.organization_id == auth.organization_id,
            Activity.lead_id == lead.id,
        )
        .order_by(Activity.occurred_at.desc())
        .limit(limit)
    ).all()
    activities = [
        {
            "id": str(a.id),
            "activity_type": a.activity_type,
            "subject": a.subject,
            "body": a.body,
            "occurred_at": a.occurred_at.isoformat() if a.occurred_at else None,
        }
        for a in rows
    ]
    return {
        "lead": {
            "id": str(lead.id),
            "title": lead.title,
            "status": lead.status,
            "notes": lead.notes,
            "contact_id": str(lead.contact_id) if lead.contact_id else None,
        },
        "activities": activities,
    }


@router.post("/lead-brief", response_model=AIResponse)
async def lead_brief(
    body: AIRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
    provider: AIProvider = Depends(provider_dep),
) -> AIResponse:
    """Summarize authorized notes and recent activity for a lead."""
    lead_id = _resolve_lead_id(body)
    lead = get_org_lead(db, lead_id, auth)
    _assert_lead_visible(lead, auth)
    context = _lead_activity_context(db, lead, auth)
    enriched = AIRequest(
        input={**body.input, "context": context},
        context_ids=[lead.id],
        options=body.options,
    )
    return await provider.lead_brief(enriched)


@router.post("/follow-up-draft", response_model=AIResponse)
async def follow_up_draft(
    body: AIRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
    provider: AIProvider = Depends(provider_dep),
) -> AIResponse:
    """Draft a tailored follow-up. Never auto-sends; user must edit/copy."""
    lead_id = _resolve_lead_id(body)
    lead = get_org_lead(db, lead_id, auth)
    _assert_lead_visible(lead, auth)
    context = _lead_activity_context(db, lead, auth)
    enriched = AIRequest(
        input={**body.input, "context": context},
        context_ids=[lead.id],
        options=body.options,
    )
    response = await provider.follow_up_draft(enriched)
    # Hard guarantee: draft only
    response.requires_confirmation = True
    response.result["auto_sent"] = False
    if "never auto-sent" not in response.explanation.lower():
        response.explanation += " Never auto-sent."
    return response


@router.post("/next-actions", response_model=AIResponse)
async def next_actions(
    body: AIRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
    provider: AIProvider = Depends(provider_dep),
) -> AIResponse:
    """
    Next-best-action Inbox: prioritize overdue tasks, stale deals,
    and leads without a next step. Each item includes an explainable reason.
    Creating a task from an item is done via POST /tasks (never auto-mutates).
    """
    stale_days = int(body.options.get("stale_days") or DEFAULT_STALE_DAYS)
    limit = int(body.options.get("limit") or 50)
    items = build_next_actions(
        db,
        organization_id=auth.organization_id,
        role=auth.role,
        user_id=auth.user_id,
        stale_days=max(1, stale_days),
        now=datetime.now(UTC),
        limit=max(1, min(limit, 100)),
    )
    enriched = AIRequest(
        input={
            **body.input,
            "items": [item.to_dict() for item in items],
        },
        context_ids=body.context_ids,
        options=body.options,
    )
    response = await provider.next_actions(enriched)
    response.requires_confirmation = True
    response.result["items"] = [item.to_dict() for item in items]
    response.result["generated_at"] = datetime.now(UTC).isoformat()
    return response
