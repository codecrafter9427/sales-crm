"""Sales reports — stage conversion and pipeline by owner."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.db import get_db
from app.core.deps import AuthContext, get_current_user
from app.core.errors import ApiError
from app.models import Deal, Pipeline, User, UserRole
from app.schemas.reports import (
    PipelineByOwnerRow,
    SalesReportsResponse,
    StageConversionRow,
)

router = APIRouter()


@router.get("/sales", response_model=SalesReportsResponse)
def sales_reports(
    pipeline_id: UUID | None = Query(None),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SalesReportsResponse:
    pipeline_q = (
        select(Pipeline)
        .options(selectinload(Pipeline.stages))
        .where(
            Pipeline.organization_id == auth.organization_id,
            Pipeline.is_active.is_(True),
        )
    )
    if pipeline_id is not None:
        pipeline_q = pipeline_q.where(Pipeline.id == pipeline_id)
    else:
        pipeline_q = pipeline_q.where(Pipeline.is_default.is_(True))

    pipeline = db.scalar(pipeline_q.order_by(Pipeline.name))
    if pipeline is None and pipeline_id is not None:
        raise ApiError(status_code=404, code="not_found", message="Pipeline not found")
    if pipeline is None:
        # Fall back to any active pipeline
        pipeline = db.scalar(
            select(Pipeline)
            .options(selectinload(Pipeline.stages))
            .where(
                Pipeline.organization_id == auth.organization_id,
                Pipeline.is_active.is_(True),
            )
            .order_by(Pipeline.name)
        )
    if pipeline is None:
        return SalesReportsResponse(
            organization_id=auth.organization_id,
            pipeline_id=None,
            pipeline_name=None,
            stage_conversion=[],
            pipeline_by_owner=[],
            open_pipeline_value=Decimal("0"),
            won_total=Decimal("0"),
            lost_total=Decimal("0"),
        )

    deal_filters = [
        Deal.organization_id == auth.organization_id,
        Deal.pipeline_id == pipeline.id,
        Deal.archived.is_(False),
    ]
    if auth.role == UserRole.SALES_REP.value:
        deal_filters.append(Deal.owner_user_id == auth.user_id)

    deals = list(db.scalars(select(Deal).where(*deal_filters)).all())
    total_deals = len(deals) or 1

    stage_by_id = {s.id: s for s in pipeline.stages}
    stage_counts: dict[UUID, list[Deal]] = defaultdict(list)
    for deal in deals:
        stage_counts[deal.stage_id].append(deal)

    stage_conversion: list[StageConversionRow] = []
    open_value = Decimal("0")
    won_total = Decimal("0")
    lost_total = Decimal("0")

    for stage in sorted(pipeline.stages, key=lambda s: s.position):
        members = stage_counts.get(stage.id, [])
        amount = sum((d.amount for d in members), Decimal("0"))
        if stage.is_won:
            won_total += amount
        elif stage.is_lost:
            lost_total += amount
        else:
            open_value += amount
        stage_conversion.append(
            StageConversionRow(
                stage_id=stage.id,
                stage_name=stage.name,
                position=stage.position,
                is_won=stage.is_won,
                is_lost=stage.is_lost,
                deal_count=len(members),
                total_amount=amount,
                share_of_pipeline=round(len(members) / total_deals, 4),
            )
        )

    owner_ids = {d.owner_user_id for d in deals if d.owner_user_id}
    users = {
        u.id: u
        for u in db.scalars(
            select(User).where(
                User.organization_id == auth.organization_id,
                User.id.in_(owner_ids) if owner_ids else User.id.is_(None),
            )
        ).all()
    } if owner_ids else {}

    by_owner: dict[UUID | None, list[Deal]] = defaultdict(list)
    for deal in deals:
        by_owner[deal.owner_user_id].append(deal)

    owner_rows: list[PipelineByOwnerRow] = []
    for owner_id, members in sorted(
        by_owner.items(),
        key=lambda item: (
            users[item[0]].full_name if item[0] and item[0] in users else "zzz",
        ),
    ):
        open_amt = Decimal("0")
        won_amt = Decimal("0")
        lost_amt = Decimal("0")
        open_n = won_n = lost_n = 0
        for deal in members:
            stage = stage_by_id.get(deal.stage_id)
            if stage is None:
                open_amt += deal.amount
                open_n += 1
            elif stage.is_won:
                won_amt += deal.amount
                won_n += 1
            elif stage.is_lost:
                lost_amt += deal.amount
                lost_n += 1
            else:
                open_amt += deal.amount
                open_n += 1
        user = users.get(owner_id) if owner_id else None
        owner_rows.append(
            PipelineByOwnerRow(
                owner_user_id=owner_id,
                owner_email=user.email if user else None,
                owner_name=user.full_name if user else "Unassigned",
                open_deal_count=open_n,
                open_amount=open_amt,
                won_deal_count=won_n,
                won_amount=won_amt,
                lost_deal_count=lost_n,
                lost_amount=lost_amt,
            )
        )

    return SalesReportsResponse(
        organization_id=auth.organization_id,
        pipeline_id=pipeline.id,
        pipeline_name=pipeline.name,
        stage_conversion=stage_conversion,
        pipeline_by_owner=owner_rows,
        open_pipeline_value=open_value,
        won_total=won_total,
        lost_total=lost_total,
    )
