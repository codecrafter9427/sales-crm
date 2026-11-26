from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class DealOut(BaseModel):
    id: UUID
    organization_id: UUID
    pipeline_id: UUID
    stage_id: UUID
    company_id: UUID | None = None
    contact_id: UUID | None = None
    owner_user_id: UUID | None = None
    name: str
    amount: Decimal
    currency: str
    probability: int
    expected_close_date: date | None = None
    won_reason: str | None = None
    lost_reason: str | None = None
    archived: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DealListResponse(BaseModel):
    items: list[DealOut]
    page: int
    page_size: int
    total: int
    organization_id: UUID


class DealCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    pipeline_id: UUID
    stage_id: UUID
    amount: Decimal = Field(default=Decimal("0"), ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    probability: int | None = Field(default=None, ge=0, le=100)
    expected_close_date: date | None = None
    company_id: UUID | None = None
    contact_id: UUID | None = None
    owner_user_id: UUID | None = None


class DealUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    amount: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    probability: int | None = Field(default=None, ge=0, le=100)
    expected_close_date: date | None = None
    company_id: UUID | None = None
    contact_id: UUID | None = None
    owner_user_id: UUID | None = None
    archived: bool | None = None


class DealStageUpdateRequest(BaseModel):
    stage_id: UUID
    confirm_won_lost: bool = False
    won_reason: str | None = None
    lost_reason: str | None = None
