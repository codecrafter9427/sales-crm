"""Audit event list schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class AuditEventOut(BaseModel):
    id: UUID
    organization_id: UUID
    actor_user_id: UUID | None
    entity_type: str
    entity_id: UUID | None
    action: str
    summary: str
    details_json: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditEventListResponse(BaseModel):
    items: list[AuditEventOut]
    page: int
    page_size: int
    total: int
    organization_id: UUID
