"""Deals — org-scoped CRUD and pipeline stage updates."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.org_helpers import (
    ensure_optional_company,
    ensure_optional_contact,
    ensure_optional_user,
    get_org_pipeline,
    get_org_stage,
)
from app.core.db import get_db
from app.core.deps import (
    AuthContext,
    assert_owner_access,
    assert_same_org,
    get_current_user,
)
from app.core.errors import ApiError
from app.models import Deal, UserRole
from app.schemas.deals import (
    DealCreateRequest,
    DealListResponse,
    DealOut,
    DealStageUpdateRequest,
    DealUpdateRequest,
)
from app.services.audit import write_audit

router = APIRouter()


@router.get("", response_model=DealListResponse)
def list_deals(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: str | None = Query(None),
    pipeline_id: UUID | None = Query(None),
    stage_id: UUID | None = Query(None),
    owner_user_id: UUID | None = Query(None),
    include_archived: bool = Query(False),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DealListResponse:
    filters = [Deal.organization_id == auth.organization_id]
    if not include_archived:
        filters.append(Deal.archived.is_(False))
    if pipeline_id:
        filters.append(Deal.pipeline_id == pipeline_id)
    if stage_id:
        filters.append(Deal.stage_id == stage_id)
    if owner_user_id:
        filters.append(Deal.owner_user_id == owner_user_id)
    if auth.role == UserRole.SALES_REP.value:
        filters.append(Deal.owner_user_id == auth.user_id)
    if search:
        term = f"%{search.strip()}%"
        filters.append(Deal.name.ilike(term))

    total = db.scalar(select(func.count()).select_from(Deal).where(*filters)) or 0
    rows = db.scalars(
        select(Deal)
        .where(*filters)
        .order_by(Deal.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return DealListResponse(
        items=[DealOut.model_validate(r) for r in rows],
        page=page,
        page_size=page_size,
        total=total,
        organization_id=auth.organization_id,
    )


@router.get("/{deal_id}", response_model=DealOut)
def get_deal(
    deal_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DealOut:
    deal = db.get(Deal, deal_id)
    if deal is None:
        raise ApiError(status_code=404, code="not_found", message="Deal not found")
    assert_same_org(deal.organization_id, auth)
    if auth.role == UserRole.SALES_REP.value and deal.owner_user_id != auth.user_id:
        raise ApiError(status_code=404, code="not_found", message="Deal not found")
    return DealOut.model_validate(deal)


@router.post("", response_model=DealOut, status_code=201)
def create_deal(
    body: DealCreateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DealOut:
    pipeline = get_org_pipeline(db, body.pipeline_id, auth)
    stage = get_org_stage(db, body.stage_id, auth, pipeline_id=pipeline.id)
    ensure_optional_company(db, body.company_id, auth)
    ensure_optional_contact(db, body.contact_id, auth)
    owner_id = body.owner_user_id or auth.user_id
    ensure_optional_user(db, owner_id, auth)

    probability = (
        body.probability if body.probability is not None else stage.probability
    )
    deal = Deal(
        organization_id=auth.organization_id,
        pipeline_id=pipeline.id,
        stage_id=stage.id,
        company_id=body.company_id,
        contact_id=body.contact_id,
        owner_user_id=owner_id,
        name=body.name.strip(),
        amount=body.amount,
        currency=body.currency.upper(),
        probability=probability,
        expected_close_date=body.expected_close_date,
    )
    db.add(deal)
    db.commit()
    db.refresh(deal)
    return DealOut.model_validate(deal)


@router.patch("/{deal_id}", response_model=DealOut)
def update_deal(
    deal_id: UUID,
    body: DealUpdateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DealOut:
    deal = db.get(Deal, deal_id)
    if deal is None:
        raise ApiError(status_code=404, code="not_found", message="Deal not found")
    assert_same_org(deal.organization_id, auth)
    assert_owner_access(deal.owner_user_id, auth, message="Deal not found")

    data = body.model_dump(exclude_unset=True)
    if "company_id" in data:
        ensure_optional_company(db, data["company_id"], auth)
    if "contact_id" in data:
        ensure_optional_contact(db, data["contact_id"], auth)
    if "owner_user_id" in data:
        ensure_optional_user(db, data["owner_user_id"], auth)
        # Sales Reps cannot reassign ownership away from themselves.
        if (
            auth.role == UserRole.SALES_REP.value
            and data["owner_user_id"] is not None
            and data["owner_user_id"] != auth.user_id
        ):
            raise ApiError(
                status_code=403,
                code="forbidden",
                message="Sales Reps cannot reassign deal ownership",
            )
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    if "currency" in data and data["currency"] is not None:
        data["currency"] = data["currency"].upper()

    changed = {
        key: {"from": getattr(deal, key), "to": value}
        for key, value in data.items()
        if getattr(deal, key) != value
    }
    for key, value in data.items():
        setattr(deal, key, value)

    if changed:
        # Serialize UUID/Decimal-friendly values for audit details.
        details = {
            k: {
                "from": str(v["from"]) if v["from"] is not None else None,
                "to": str(v["to"]) if v["to"] is not None else None,
            }
            for k, v in changed.items()
        }
        write_audit(
            db,
            organization_id=auth.organization_id,
            actor_user_id=auth.user_id,
            entity_type="deal",
            entity_id=deal.id,
            action="update",
            summary=f"Deal updated ({', '.join(sorted(changed.keys()))})",
            details=details,
        )

    db.commit()
    db.refresh(deal)
    return DealOut.model_validate(deal)


@router.patch("/{deal_id}/stage", response_model=DealOut)
def update_deal_stage(
    deal_id: UUID,
    body: DealStageUpdateRequest,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DealOut:
    deal = db.get(Deal, deal_id)
    if deal is None:
        raise ApiError(status_code=404, code="not_found", message="Deal not found")
    assert_same_org(deal.organization_id, auth)
    assert_owner_access(deal.owner_user_id, auth, message="Deal not found")

    stage = get_org_stage(db, body.stage_id, auth, pipeline_id=deal.pipeline_id)

    if (stage.is_won or stage.is_lost) and not body.confirm_won_lost:
        raise ApiError(
            status_code=400,
            code="confirmation_required",
            message="Moving to Won or Lost requires confirm_won_lost=true",
            details={"stage": stage.name, "is_won": stage.is_won, "is_lost": stage.is_lost},
        )

    previous_stage_id = deal.stage_id
    deal.stage_id = stage.id
    deal.probability = stage.probability

    if stage.is_won:
        deal.won_reason = body.won_reason
        deal.lost_reason = None
    elif stage.is_lost:
        deal.lost_reason = body.lost_reason
        deal.won_reason = None
    else:
        deal.won_reason = None
        deal.lost_reason = None

    write_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user_id,
        entity_type="deal",
        entity_id=deal.id,
        action="stage_change",
        summary=f"Deal stage changed to {stage.name}",
        details={
            "from_stage_id": str(previous_stage_id),
            "to_stage_id": str(stage.id),
            "stage_name": stage.name,
        },
    )
    db.commit()
    db.refresh(deal)
    return DealOut.model_validate(deal)


@router.delete("/{deal_id}", response_model=DealOut)
def archive_deal(
    deal_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DealOut:
    deal = db.get(Deal, deal_id)
    if deal is None:
        raise ApiError(status_code=404, code="not_found", message="Deal not found")
    assert_same_org(deal.organization_id, auth)
    assert_owner_access(deal.owner_user_id, auth, message="Deal not found")
    deal.archived = True
    write_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user_id,
        entity_type="deal",
        entity_id=deal.id,
        action="archive",
        summary="Deal archived",
        details={"archived": True},
    )
    db.commit()
    db.refresh(deal)
    return DealOut.model_validate(deal)
