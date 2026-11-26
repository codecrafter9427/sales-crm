from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ContactListItem(BaseModel):
    id: UUID
    organization_id: UUID
    company_id: UUID | None
    owner_user_id: UUID | None
    first_name: str
    last_name: str
    email: str | None = None
    phone: str | None = None
    title: str | None = None
    notes: str | None = None
    archived: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ContactListResponse(BaseModel):
    items: list[ContactListItem]
    page: int
    page_size: int
    total: int
    organization_id: UUID


class ContactCreateRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: str | None = None
    phone: str | None = None
    title: str | None = Field(default=None, max_length=120)
    company_id: UUID | None = None
    owner_user_id: UUID | None = None
    notes: str | None = None


class ContactUpdateRequest(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = None
    phone: str | None = None
    title: str | None = Field(default=None, max_length=120)
    company_id: UUID | None = None
    owner_user_id: UUID | None = None
    notes: str | None = None
    archived: bool | None = None
