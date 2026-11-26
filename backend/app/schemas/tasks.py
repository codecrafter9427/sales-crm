from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class TaskOut(BaseModel):
    id: UUID
    organization_id: UUID
    assignee_user_id: UUID | None = None
    created_by_user_id: UUID | None = None
    lead_id: UUID | None = None
    deal_id: UUID | None = None
    contact_id: UUID | None = None
    title: str
    description: str | None = None
    due_at: datetime | None = None
    priority: str
    status: str
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    items: list[TaskOut]
    page: int
    page_size: int
    total: int
    organization_id: UUID


class TaskCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    due_at: datetime | None = None
    priority: str = Field(default="medium", max_length=20)
    assignee_user_id: UUID | None = None
    lead_id: UUID | None = None
    deal_id: UUID | None = None
    contact_id: UUID | None = None


class TaskUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    due_at: datetime | None = None
    priority: str | None = Field(default=None, max_length=20)
    status: str | None = Field(default=None, max_length=20)
    assignee_user_id: UUID | None = None
    lead_id: UUID | None = None
    deal_id: UUID | None = None
    contact_id: UUID | None = None
