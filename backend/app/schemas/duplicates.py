"""Schemas for contact duplicate detection and merge."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.contacts import ContactListItem


class DuplicateMatch(BaseModel):
    match_on: str  # email | phone
    match_value: str
    contacts: list[ContactListItem]


class DuplicateListResponse(BaseModel):
    groups: list[DuplicateMatch]
    organization_id: UUID


class ContactMergeRequest(BaseModel):
    primary_id: UUID
    secondary_id: UUID
    # Prefer non-null fields from secondary into primary nulls (default True)
    fill_empty_from_secondary: bool = True


class ContactMergeResponse(BaseModel):
    primary: ContactListItem
    secondary: ContactListItem
    reassigned: dict[str, int]
    message: str


class CsvImportResult(BaseModel):
    created: int
    skipped: int
    errors: list[str] = Field(default_factory=list)
    created_ids: list[UUID] = Field(default_factory=list)


class ContactExportRow(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: str | None
    phone: str | None
    title: str | None
    company_id: UUID | None
    notes: str | None
    archived: bool
    created_at: datetime
