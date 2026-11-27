"""Sales report response schemas."""

from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class StageConversionRow(BaseModel):
    stage_id: UUID
    stage_name: str
    position: int
    is_won: bool
    is_lost: bool
    deal_count: int
    total_amount: Decimal
    share_of_pipeline: float = Field(
        description="Fraction of all deals in this pipeline (0–1)"
    )


class PipelineByOwnerRow(BaseModel):
    owner_user_id: UUID | None
    owner_email: str | None
    owner_name: str | None
    open_deal_count: int
    open_amount: Decimal
    won_deal_count: int
    won_amount: Decimal
    lost_deal_count: int
    lost_amount: Decimal


class SourceConversionRow(BaseModel):
    source_id: UUID | None
    source_name: str
    lead_count: int
    by_status: dict[str, int]
    converted_count: int
    conversion_rate: float = Field(
        description="converted / lead_count (0–1); lead-centric, not deal revenue"
    )


class WonLostReasonRow(BaseModel):
    outcome: str = Field(description="won | lost")
    reason_key: str
    display_reason: str
    deal_count: int
    total_amount: Decimal


class SalesReportsResponse(BaseModel):
    organization_id: UUID
    pipeline_id: UUID | None
    pipeline_name: str | None
    stage_conversion: list[StageConversionRow]
    pipeline_by_owner: list[PipelineByOwnerRow]
    source_conversion: list[SourceConversionRow] = Field(default_factory=list)
    won_lost_reasons: list[WonLostReasonRow] = Field(default_factory=list)
    open_pipeline_value: Decimal
    won_total: Decimal
    lost_total: Decimal
    lead_conversion_rate: float = 0.0


class SourceConversionResponse(BaseModel):
    organization_id: UUID
    source_conversion: list[SourceConversionRow]
    lead_conversion_rate: float
    total_leads: int


class WonLostReasonsResponse(BaseModel):
    organization_id: UUID
    pipeline_id: UUID | None
    pipeline_name: str | None
    won_lost_reasons: list[WonLostReasonRow]
