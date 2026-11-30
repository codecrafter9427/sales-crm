"""Org-scoped audit history — read-only."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import AuthContext, get_current_user
from app.models import AuditEvent, Deal, Lead, UserRole
from app.schemas.audit import AuditEventListResponse, AuditEventOut

router = APIRouter()


@router.get("", response_model=AuditEventListResponse)
def list_audit_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    entity_type: str | None = Query(None),
    entity_id: UUID | None = Query(None),
    action: str | None = Query(None),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuditEventListResponse:
    filters = [AuditEvent.organization_id == auth.organization_id]
    if entity_type:
        filters.append(AuditEvent.entity_type == entity_type.strip().lower())
    if entity_id is not None:
        filters.append(AuditEvent.entity_id == entity_id)
    if action:
        filters.append(AuditEvent.action == action.strip().lower())

    # Sales Reps only see audit rows for leads/deals they own (or actor = self).
    if auth.role == UserRole.SALES_REP.value:
        owned_lead_ids = select(Lead.id).where(
            Lead.organization_id == auth.organization_id,
            Lead.owner_user_id == auth.user_id,
        )
        owned_deal_ids = select(Deal.id).where(
            Deal.organization_id == auth.organization_id,
            Deal.owner_user_id == auth.user_id,
        )
        filters.append(
            or_(
                AuditEvent.actor_user_id == auth.user_id,
                and_(
                    AuditEvent.entity_type == "lead",
                    AuditEvent.entity_id.in_(owned_lead_ids),
                ),
                and_(
                    AuditEvent.entity_type == "deal",
                    AuditEvent.entity_id.in_(owned_deal_ids),
                ),
            )
        )

    total = db.scalar(select(func.count()).select_from(AuditEvent).where(*filters)) or 0
    rows = db.scalars(
        select(AuditEvent)
        .where(*filters)
        .order_by(AuditEvent.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return AuditEventListResponse(
        items=[AuditEventOut.model_validate(r) for r in rows],
        page=page,
        page_size=page_size,
        total=total,
        organization_id=auth.organization_id,
    )
