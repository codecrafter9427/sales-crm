from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.deals import DealOut


class PipelineStageOut(BaseModel):
    id: UUID
    organization_id: UUID
    pipeline_id: UUID
    name: str
    position: int
    probability: int
    is_won: bool
    is_lost: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PipelineStageTotals(BaseModel):
    stage_id: UUID
    stage_name: str
    position: int
    is_won: bool
    is_lost: bool
    deal_count: int
    total_amount: Decimal
    deals: list[DealOut] = []


class PipelineOut(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    is_default: bool
    is_active: bool
    stages: list[PipelineStageOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PipelineListResponse(BaseModel):
    items: list[PipelineOut]
    organization_id: UUID


class PipelineBoardResponse(BaseModel):
    pipeline: PipelineOut
    stages: list[PipelineStageTotals]
    open_pipeline_value: Decimal
    won_total: Decimal
    lost_total: Decimal
    organization_id: UUID
