"""Sales reports — stage, owner, source conversion, won/lost reasons, CSV."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.db import get_db
from app.core.deps import AuthContext, get_current_user
from app.core.errors import ApiError
from app.models import Deal, Lead, Pipeline, User, UserRole
from app.schemas.reports import (
    PipelineByOwnerRow,
    SalesReportsResponse,
    SourceConversionResponse,
    SourceConversionRow,
    StageConversionRow,
    WonLostReasonRow,
    WonLostReasonsResponse,
)
from app.services.report_calcs import (
    DealAmountInput,
    LeadSourceInput,
    StageInput,
    calc_source_conversion,
    calc_stage_conversion,
    calc_won_lost_reasons,
    overall_lead_conversion_rate,
)
from app.services.csv_io import rows_to_csv

router = APIRouter()


def _resolve_pipeline(
    db: Session,
    auth: AuthContext,
    pipeline_id: UUID | None,
) -> Pipeline | None:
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
        pipeline = db.scalar(
            select(Pipeline)
            .options(selectinload(Pipeline.stages))
            .where(
                Pipeline.organization_id == auth.organization_id,
                Pipeline.is_active.is_(True),
            )
            .order_by(Pipeline.name)
        )
    return pipeline


def _deal_filters(auth: AuthContext, pipeline: Pipeline) -> list:
    filters = [
        Deal.organization_id == auth.organization_id,
        Deal.pipeline_id == pipeline.id,
        Deal.archived.is_(False),
    ]
    if auth.role == UserRole.SALES_REP.value:
        filters.append(Deal.owner_user_id == auth.user_id)
    return filters


def _lead_filters(auth: AuthContext) -> list:
    filters = [
        Lead.organization_id == auth.organization_id,
        Lead.archived.is_(False),
    ]
    if auth.role == UserRole.SALES_REP.value:
        filters.append(Lead.owner_user_id == auth.user_id)
    return filters


def _load_deals(db: Session, auth: AuthContext, pipeline: Pipeline) -> list[Deal]:
    return list(db.scalars(select(Deal).where(*_deal_filters(auth, pipeline))).all())


def _load_leads(db: Session, auth: AuthContext) -> list[Lead]:
    return list(
        db.scalars(
            select(Lead)
            .options(selectinload(Lead.source))
            .where(*_lead_filters(auth))
        ).all()
    )


def _stage_inputs(pipeline: Pipeline) -> list[StageInput]:
    return [
        StageInput(
            stage_id=s.id,
            stage_name=s.name,
            position=s.position,
            is_won=s.is_won,
            is_lost=s.is_lost,
        )
        for s in pipeline.stages
    ]


def _deal_inputs(deals: list[Deal]) -> list[DealAmountInput]:
    return [
        DealAmountInput(
            stage_id=d.stage_id,
            amount=d.amount,
            owner_user_id=d.owner_user_id,
            won_reason=d.won_reason,
            lost_reason=d.lost_reason,
        )
        for d in deals
    ]


def _lead_inputs(leads: list[Lead]) -> list[LeadSourceInput]:
    return [
        LeadSourceInput(
            lead_id=lead.id,
            source_id=lead.source_id,
            source_name=lead.source.name if lead.source else None,
            status=lead.status,
            owner_user_id=lead.owner_user_id,
        )
        for lead in leads
    ]


def _owner_rows(
    db: Session,
    auth: AuthContext,
    deals: list[Deal],
    stage_by_id: dict[UUID, object],
) -> list[PipelineByOwnerRow]:
    owner_ids = {d.owner_user_id for d in deals if d.owner_user_id}
    users = (
        {
            u.id: u
            for u in db.scalars(
                select(User).where(
                    User.organization_id == auth.organization_id,
                    User.id.in_(owner_ids),
                )
            ).all()
        }
        if owner_ids
        else {}
    )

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
            elif getattr(stage, "is_won", False):
                won_amt += deal.amount
                won_n += 1
            elif getattr(stage, "is_lost", False):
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
    return owner_rows


def build_sales_report(
    db: Session,
    auth: AuthContext,
    pipeline_id: UUID | None = None,
) -> SalesReportsResponse:
    pipeline = _resolve_pipeline(db, auth, pipeline_id)
    leads = _load_leads(db, auth)
    lead_inputs = _lead_inputs(leads)
    source_rows = [
        SourceConversionRow(
            source_id=r.source_id,
            source_name=r.source_name,
            lead_count=r.lead_count,
            by_status=r.by_status,
            converted_count=r.converted_count,
            conversion_rate=r.conversion_rate,
        )
        for r in calc_source_conversion(lead_inputs)
    ]
    lead_rate = overall_lead_conversion_rate(lead_inputs)

    if pipeline is None:
        return SalesReportsResponse(
            organization_id=auth.organization_id,
            pipeline_id=None,
            pipeline_name=None,
            stage_conversion=[],
            pipeline_by_owner=[],
            source_conversion=source_rows,
            won_lost_reasons=[],
            open_pipeline_value=Decimal("0"),
            won_total=Decimal("0"),
            lost_total=Decimal("0"),
            lead_conversion_rate=lead_rate,
        )

    deals = _load_deals(db, auth, pipeline)
    stages = _stage_inputs(pipeline)
    stage_calcs, totals = calc_stage_conversion(stages, _deal_inputs(deals))
    stage_conversion = [
        StageConversionRow(
            stage_id=r.stage_id,
            stage_name=r.stage_name,
            position=r.position,
            is_won=r.is_won,
            is_lost=r.is_lost,
            deal_count=r.deal_count,
            total_amount=r.total_amount,
            share_of_pipeline=r.share_of_pipeline,
        )
        for r in stage_calcs
    ]
    reason_calcs = calc_won_lost_reasons(_deal_inputs(deals), stages)
    won_lost = [
        WonLostReasonRow(
            outcome=r.outcome,
            reason_key=r.reason_key,
            display_reason=r.display_reason,
            deal_count=r.deal_count,
            total_amount=r.total_amount,
        )
        for r in reason_calcs
    ]
    stage_by_id = {s.id: s for s in pipeline.stages}
    return SalesReportsResponse(
        organization_id=auth.organization_id,
        pipeline_id=pipeline.id,
        pipeline_name=pipeline.name,
        stage_conversion=stage_conversion,
        pipeline_by_owner=_owner_rows(db, auth, deals, stage_by_id),
        source_conversion=source_rows,
        won_lost_reasons=won_lost,
        open_pipeline_value=totals.open_pipeline_value,
        won_total=totals.won_total,
        lost_total=totals.lost_total,
        lead_conversion_rate=lead_rate,
    )


@router.get("/sales", response_model=SalesReportsResponse)
def sales_reports(
    pipeline_id: UUID | None = Query(None),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SalesReportsResponse:
    return build_sales_report(db, auth, pipeline_id)


@router.get("/source-conversion", response_model=SourceConversionResponse)
def source_conversion_report(
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SourceConversionResponse:
    leads = _load_leads(db, auth)
    lead_inputs = _lead_inputs(leads)
    rows = [
        SourceConversionRow(
            source_id=r.source_id,
            source_name=r.source_name,
            lead_count=r.lead_count,
            by_status=r.by_status,
            converted_count=r.converted_count,
            conversion_rate=r.conversion_rate,
        )
        for r in calc_source_conversion(lead_inputs)
    ]
    return SourceConversionResponse(
        organization_id=auth.organization_id,
        source_conversion=rows,
        lead_conversion_rate=overall_lead_conversion_rate(lead_inputs),
        total_leads=len(leads),
    )


@router.get("/won-lost-reasons", response_model=WonLostReasonsResponse)
def won_lost_reasons_report(
    pipeline_id: UUID | None = Query(None),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WonLostReasonsResponse:
    pipeline = _resolve_pipeline(db, auth, pipeline_id)
    if pipeline is None:
        return WonLostReasonsResponse(
            organization_id=auth.organization_id,
            pipeline_id=None,
            pipeline_name=None,
            won_lost_reasons=[],
        )
    deals = _load_deals(db, auth, pipeline)
    stages = _stage_inputs(pipeline)
    rows = [
        WonLostReasonRow(
            outcome=r.outcome,
            reason_key=r.reason_key,
            display_reason=r.display_reason,
            deal_count=r.deal_count,
            total_amount=r.total_amount,
        )
        for r in calc_won_lost_reasons(_deal_inputs(deals), stages)
    ]
    return WonLostReasonsResponse(
        organization_id=auth.organization_id,
        pipeline_id=pipeline.id,
        pipeline_name=pipeline.name,
        won_lost_reasons=rows,
    )


@router.get("/sales/export.csv")
def export_sales_csv(
    pipeline_id: UUID | None = Query(None),
    slice: str = Query(
        "stage",
        description="stage | owner | source | won_lost",
    ),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    report = build_sales_report(db, auth, pipeline_id)
    slice_key = slice.strip().lower()
    if slice_key == "stage":
        fields = [
            "stage_name",
            "position",
            "is_won",
            "is_lost",
            "deal_count",
            "total_amount",
            "share_of_pipeline",
        ]
        rows = [
            {
                "stage_name": r.stage_name,
                "position": r.position,
                "is_won": r.is_won,
                "is_lost": r.is_lost,
                "deal_count": r.deal_count,
                "total_amount": str(r.total_amount),
                "share_of_pipeline": r.share_of_pipeline,
            }
            for r in report.stage_conversion
        ]
    elif slice_key == "owner":
        fields = [
            "owner_name",
            "owner_email",
            "open_deal_count",
            "open_amount",
            "won_deal_count",
            "won_amount",
            "lost_deal_count",
            "lost_amount",
        ]
        rows = [
            {
                "owner_name": r.owner_name,
                "owner_email": r.owner_email or "",
                "open_deal_count": r.open_deal_count,
                "open_amount": str(r.open_amount),
                "won_deal_count": r.won_deal_count,
                "won_amount": str(r.won_amount),
                "lost_deal_count": r.lost_deal_count,
                "lost_amount": str(r.lost_amount),
            }
            for r in report.pipeline_by_owner
        ]
    elif slice_key == "source":
        fields = [
            "source_name",
            "lead_count",
            "converted_count",
            "conversion_rate",
            "by_status",
        ]
        rows = [
            {
                "source_name": r.source_name,
                "lead_count": r.lead_count,
                "converted_count": r.converted_count,
                "conversion_rate": r.conversion_rate,
                "by_status": str(r.by_status),
            }
            for r in report.source_conversion
        ]
    elif slice_key in ("won_lost", "won-lost", "reasons"):
        fields = [
            "outcome",
            "display_reason",
            "deal_count",
            "total_amount",
        ]
        rows = [
            {
                "outcome": r.outcome,
                "display_reason": r.display_reason,
                "deal_count": r.deal_count,
                "total_amount": str(r.total_amount),
            }
            for r in report.won_lost_reasons
        ]
    else:
        raise ApiError(
            status_code=422,
            code="validation_error",
            message="Invalid slice; use stage, owner, source, or won_lost",
        )

    csv_body = rows_to_csv(fields, rows)
    filename = f"sales_report_{slice_key}.csv"
    return Response(
        content=csv_body,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
