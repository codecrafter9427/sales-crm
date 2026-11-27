"""Business Insights connector (read-only) schemas."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.reports import (
    SourceConversionRow,
    StageConversionRow,
    WonLostReasonRow,
)


class InsightsEnvelope(BaseModel):
    api_version: str = "insights.v1"
    organization_id: UUID
    generated_at: datetime
    source: dict[str, str] = Field(
        default_factory=lambda: {
            "product": "sales-crm",
            "mode": "live_aggregate",
        }
    )


class InsightsHealthResponse(InsightsEnvelope):
    status: str = "ok"
    service: str = "sales-crm"


class InsightsSummaryResponse(InsightsEnvelope):
    currency: str = "USD"
    pipeline_id: UUID | None = None
    pipeline_name: str | None = None
    open_pipeline_value: Decimal
    won_total: Decimal
    lost_total: Decimal
    won_deal_count: int
    lost_deal_count: int
    open_deal_count: int
    overdue_task_count: int
    lead_conversion_rate: float = 0.0


class InsightsPipelineByStageResponse(InsightsEnvelope):
    pipeline_id: UUID | None
    pipeline_name: str | None
    stage_conversion: list[StageConversionRow]


class InsightsSourceConversionResponse(InsightsEnvelope):
    source_conversion: list[SourceConversionRow]
    lead_conversion_rate: float


class InsightsWonLostResponse(InsightsEnvelope):
    pipeline_id: UUID | None
    pipeline_name: str | None
    won_lost_reasons: list[WonLostReasonRow]


class ConnectorKeyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    scopes: str = Field(default="insights:read", max_length=200)


class ConnectorKeyOut(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    key_prefix: str
    scopes: str
    revoked_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConnectorKeyCreatedResponse(ConnectorKeyOut):
    api_key: str = Field(
        description="Raw connector secret — shown once; store hashed at rest"
    )


class ConnectorKeyListResponse(BaseModel):
    items: list[ConnectorKeyOut]
    organization_id: UUID
