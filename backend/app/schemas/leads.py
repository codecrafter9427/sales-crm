from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class LeadOut(BaseModel):
    id: UUID
    organization_id: UUID
    company_id: UUID | None = None
    contact_id: UUID | None = None
    source_id: UUID | None = None
    owner_user_id: UUID | None = None
    title: str
    status: str
    notes: str | None = None
    archived: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LeadListResponse(BaseModel):
    items: list[LeadOut]
    page: int
    page_size: int
    total: int
    organization_id: UUID


class LeadCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    status: str | None = Field(default="new", max_length=40)
    company_id: UUID | None = None
    contact_id: UUID | None = None
    source_id: UUID | None = None
    owner_user_id: UUID | None = None
    notes: str | None = None


class LeadUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    status: str | None = Field(default=None, max_length=40)
    company_id: UUID | None = None
    contact_id: UUID | None = None
    source_id: UUID | None = None
    owner_user_id: UUID | None = None
    notes: str | None = None
    archived: bool | None = None
