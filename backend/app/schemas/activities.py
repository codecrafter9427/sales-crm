from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ActivityOut(BaseModel):
    id: UUID
    organization_id: UUID
    actor_user_id: UUID | None = None
    lead_id: UUID | None = None
    deal_id: UUID | None = None
    contact_id: UUID | None = None
    company_id: UUID | None = None
    activity_type: str
    subject: str
    body: str | None = None
    occurred_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ActivityListResponse(BaseModel):
    items: list[ActivityOut]
    page: int
    page_size: int
    total: int
    organization_id: UUID


class ActivityCreateRequest(BaseModel):
    activity_type: str = Field(default="note", max_length=40)
    subject: str = Field(min_length=1, max_length=200)
    body: str | None = None
    occurred_at: datetime | None = None
    lead_id: UUID | None = None
    deal_id: UUID | None = None
    contact_id: UUID | None = None
    company_id: UUID | None = None
