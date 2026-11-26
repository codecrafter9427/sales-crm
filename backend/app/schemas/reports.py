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


class SalesReportsResponse(BaseModel):
    organization_id: UUID
    pipeline_id: UUID | None
    pipeline_name: str | None
    stage_conversion: list[StageConversionRow]
    pipeline_by_owner: list[PipelineByOwnerRow]
    open_pipeline_value: Decimal
    won_total: Decimal
    lost_total: Decimal
