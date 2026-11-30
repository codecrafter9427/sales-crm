"""Activities — create notes/calls and chronological timeline."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.org_helpers import (
    ensure_optional_company,
    ensure_optional_contact,
    get_org_deal,
    get_org_lead,
)
from app.core.db import get_db
from app.core.deps import AuthContext, get_current_user
from app.core.errors import ApiError
from app.models import Activity, ActivityType
from app.schemas.activities import (
    ActivityCreateRequest,
    ActivityListResponse,
    ActivityOut,
)

router = APIRouter()

VALID_TYPES = {t.value for t in ActivityType}


@router.get("", response_model=ActivityListResponse)
def list_activities(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    lead_id: UUID | None = Query(None),
    deal_id: UUID | None = Query(None),
    contact_id: UUID | None = Query(None),
    company_id: UUID | None = Query(None),
    chronological: bool = Query(
        True,
        description="True = oldest first (timeline); False = newest first",
    ),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivityListResponse:
    filters = [Activity.organization_id == auth.organization_id]
    # Enforce ownership when filtering by lead/deal (Sales Rep scoping).
    if lead_id:
        get_org_lead(db, lead_id, auth)
        filters.append(Activity.lead_id == lead_id)
    if deal_id:
        get_org_deal(db, deal_id, auth)
        filters.append(Activity.deal_id == deal_id)
    if contact_id:
        filters.append(Activity.contact_id == contact_id)
    if company_id:
        filters.append(Activity.company_id == company_id)

    total = db.scalar(select(func.count()).select_from(Activity).where(*filters)) or 0
    order = Activity.occurred_at.asc() if chronological else Activity.occurred_at.desc()
    rows = db.scalars(
        select(Activity)
        .where(*filters)
        .order_by(order, Activity.created_at.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return ActivityListResponse(
        items=[ActivityOut.model_validate(r) for r in rows],
        page=page,
        page_size=page_size,
        total=total,
        organization_id=auth.organization_id,
    )


@router.post("", response_model=ActivityOut, status_code=201)
def create_activity(
    body: ActivityCreateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivityOut:
    activity_type = body.activity_type.lower()
    if activity_type not in VALID_TYPES:
        raise ApiError(
            status_code=400,
            code="invalid_activity_type",
            message=f"Type must be one of: {', '.join(sorted(VALID_TYPES))}",
        )

    if body.lead_id:
        get_org_lead(db, body.lead_id, auth)
    if body.deal_id:
        get_org_deal(db, body.deal_id, auth)
    ensure_optional_contact(db, body.contact_id, auth)
    ensure_optional_company(db, body.company_id, auth)

    occurred_at = body.occurred_at or datetime.now(UTC)
    activity = Activity(
        organization_id=auth.organization_id,
        actor_user_id=auth.user_id,
        lead_id=body.lead_id,
        deal_id=body.deal_id,
        contact_id=body.contact_id,
        company_id=body.company_id,
        activity_type=activity_type,
        subject=body.subject.strip(),
        body=body.body,
        occurred_at=occurred_at,
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return ActivityOut.model_validate(activity)
