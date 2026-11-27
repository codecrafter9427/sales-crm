"""Read-only Business Insights connector — /api/v1/connectors/insights/v1/*."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.reports import build_sales_report
from app.core.connector_auth import ConnectorContext, resolve_connector_context
from app.core.db import get_db
from app.core.deps import AuthContext
from app.models import Task, TaskStatus, User
from app.schemas.connectors import (
    InsightsHealthResponse,
    InsightsPipelineByStageResponse,
    InsightsSourceConversionResponse,
    InsightsSummaryResponse,
    InsightsWonLostResponse,
)

router = APIRouter()


def _auth_as_manager(ctx: ConnectorContext) -> AuthContext:
    """AuthContext for report helpers (manager-level — no sales-rep owner filter)."""
    user = User(
        id=ctx.user_id or UUID(int=0),
        organization_id=ctx.organization_id,
        email="connector@salescrm.local",
        full_name="Insights Connector",
        password_hash="!",
        role="sales_manager",
        is_active=True,
    )
    return AuthContext(
        user_id=user.id,
        organization_id=ctx.organization_id,
        email=user.email,
        role=user.role,
        user=user,
    )


def _now() -> datetime:
    return datetime.now(UTC)


@router.get("/health", response_model=InsightsHealthResponse)
def insights_health(
    ctx: ConnectorContext = Depends(resolve_connector_context),
) -> InsightsHealthResponse:
    return InsightsHealthResponse(
        status="ok",
        service="sales-crm",
        api_version="insights.v1",
        organization_id=ctx.organization_id,
        generated_at=_now(),
    )


@router.get("/summary", response_model=InsightsSummaryResponse)
def insights_summary(
    pipeline_id: UUID | None = Query(None),
    ctx: ConnectorContext = Depends(resolve_connector_context),
    db: Session = Depends(get_db),
) -> InsightsSummaryResponse:
    auth = _auth_as_manager(ctx)
    report = build_sales_report(db, auth, pipeline_id)
    now = _now()
    overdue_count = (
        db.scalar(
            select(func.count())
            .select_from(Task)
            .where(
                Task.organization_id == ctx.organization_id,
                Task.status == TaskStatus.OPEN.value,
                Task.due_at.is_not(None),
                Task.due_at < now,
            )
        )
        or 0
    )
    open_deal_count = sum(
        r.deal_count
        for r in report.stage_conversion
        if not r.is_won and not r.is_lost
    )
    won_deal_count = sum(r.deal_count for r in report.stage_conversion if r.is_won)
    lost_deal_count = sum(r.deal_count for r in report.stage_conversion if r.is_lost)
    return InsightsSummaryResponse(
        api_version="insights.v1",
        organization_id=ctx.organization_id,
        generated_at=now,
        currency="USD",
        pipeline_id=report.pipeline_id,
        pipeline_name=report.pipeline_name,
        open_pipeline_value=report.open_pipeline_value,
        won_total=report.won_total,
        lost_total=report.lost_total,
        won_deal_count=won_deal_count,
        lost_deal_count=lost_deal_count,
        open_deal_count=open_deal_count,
        overdue_task_count=int(overdue_count),
        lead_conversion_rate=report.lead_conversion_rate,
    )


@router.get("/pipeline-by-stage", response_model=InsightsPipelineByStageResponse)
def insights_pipeline_by_stage(
    pipeline_id: UUID | None = Query(None),
    ctx: ConnectorContext = Depends(resolve_connector_context),
    db: Session = Depends(get_db),
) -> InsightsPipelineByStageResponse:
    auth = _auth_as_manager(ctx)
    report = build_sales_report(db, auth, pipeline_id)
    return InsightsPipelineByStageResponse(
        api_version="insights.v1",
        organization_id=ctx.organization_id,
        generated_at=_now(),
        pipeline_id=report.pipeline_id,
        pipeline_name=report.pipeline_name,
        stage_conversion=report.stage_conversion,
    )


@router.get("/source-conversion", response_model=InsightsSourceConversionResponse)
def insights_source_conversion(
    ctx: ConnectorContext = Depends(resolve_connector_context),
    db: Session = Depends(get_db),
) -> InsightsSourceConversionResponse:
    auth = _auth_as_manager(ctx)
    report = build_sales_report(db, auth, None)
    return InsightsSourceConversionResponse(
        api_version="insights.v1",
        organization_id=ctx.organization_id,
        generated_at=_now(),
        source_conversion=report.source_conversion,
        lead_conversion_rate=report.lead_conversion_rate,
    )


@router.get("/won-lost-reasons", response_model=InsightsWonLostResponse)
def insights_won_lost(
    pipeline_id: UUID | None = Query(None),
    ctx: ConnectorContext = Depends(resolve_connector_context),
    db: Session = Depends(get_db),
) -> InsightsWonLostResponse:
    auth = _auth_as_manager(ctx)
    report = build_sales_report(db, auth, pipeline_id)
    return InsightsWonLostResponse(
        api_version="insights.v1",
        organization_id=ctx.organization_id,
        generated_at=_now(),
        pipeline_id=report.pipeline_id,
        pipeline_name=report.pipeline_name,
        won_lost_reasons=report.won_lost_reasons,
    )
