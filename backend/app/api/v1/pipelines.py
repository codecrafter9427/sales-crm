"""Pipelines — list/get and Kanban board with stage totals."""

from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.db import get_db
from app.core.deps import AuthContext, get_current_user
from app.core.errors import ApiError
from app.models import Deal, Pipeline, UserRole
from app.schemas.deals import DealOut
from app.schemas.pipelines import (
    PipelineBoardResponse,
    PipelineListResponse,
    PipelineOut,
    PipelineStageOut,
    PipelineStageTotals,
)

router = APIRouter()


def _pipeline_out(pipeline: Pipeline) -> PipelineOut:
    return PipelineOut(
        id=pipeline.id,
        organization_id=pipeline.organization_id,
        name=pipeline.name,
        is_default=pipeline.is_default,
        is_active=pipeline.is_active,
        stages=[PipelineStageOut.model_validate(s) for s in pipeline.stages],
        created_at=pipeline.created_at,
        updated_at=pipeline.updated_at,
    )


@router.get("", response_model=PipelineListResponse)
def list_pipelines(
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PipelineListResponse:
    rows = db.scalars(
        select(Pipeline)
        .options(selectinload(Pipeline.stages))
        .where(
            Pipeline.organization_id == auth.organization_id,
            Pipeline.is_active.is_(True),
        )
        .order_by(Pipeline.name)
    ).all()
    return PipelineListResponse(
        items=[_pipeline_out(p) for p in rows],
        organization_id=auth.organization_id,
    )


@router.get("/{pipeline_id}", response_model=PipelineOut)
def get_pipeline(
    pipeline_id: UUID,
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PipelineOut:
    pipeline = db.scalar(
        select(Pipeline)
        .options(selectinload(Pipeline.stages))
        .where(Pipeline.id == pipeline_id)
    )
    if pipeline is None or pipeline.organization_id != auth.organization_id:
        raise ApiError(status_code=404, code="not_found", message="Pipeline not found")
    return _pipeline_out(pipeline)


@router.get("/{pipeline_id}/board", response_model=PipelineBoardResponse)
def get_pipeline_board(
    pipeline_id: UUID,
    include_archived: bool = Query(False),
    auth: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PipelineBoardResponse:
    pipeline = db.scalar(
        select(Pipeline)
        .options(selectinload(Pipeline.stages))
        .where(Pipeline.id == pipeline_id)
    )
    if pipeline is None or pipeline.organization_id != auth.organization_id:
        raise ApiError(status_code=404, code="not_found", message="Pipeline not found")

    deal_filters = [
        Deal.organization_id == auth.organization_id,
        Deal.pipeline_id == pipeline.id,
    ]
    if not include_archived:
        deal_filters.append(Deal.archived.is_(False))
    if auth.role == UserRole.SALES_REP.value:
        deal_filters.append(Deal.owner_user_id == auth.user_id)

    deals = db.scalars(select(Deal).where(*deal_filters)).all()
    by_stage: dict[UUID, list[Deal]] = {s.id: [] for s in pipeline.stages}
    for deal in deals:
        by_stage.setdefault(deal.stage_id, []).append(deal)

    stage_totals: list[PipelineStageTotals] = []
    open_value = Decimal("0")
    won_total = Decimal("0")
    lost_total = Decimal("0")

    for stage in sorted(pipeline.stages, key=lambda s: s.position):
        stage_deals = by_stage.get(stage.id, [])
        total_amount = sum((d.amount for d in stage_deals), Decimal("0"))
        if stage.is_won:
            won_total += total_amount
        elif stage.is_lost:
            lost_total += total_amount
        else:
            open_value += total_amount
        stage_totals.append(
            PipelineStageTotals(
                stage_id=stage.id,
                stage_name=stage.name,
                position=stage.position,
                is_won=stage.is_won,
                is_lost=stage.is_lost,
                deal_count=len(stage_deals),
                total_amount=total_amount,
                deals=[DealOut.model_validate(d) for d in stage_deals],
            )
        )

    return PipelineBoardResponse(
        pipeline=_pipeline_out(pipeline),
        stages=stage_totals,
        open_pipeline_value=open_value,
        won_total=won_total,
        lost_total=lost_total,
        organization_id=auth.organization_id,
    )
