"""Saved list-view schemas."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

ENTITY_TYPES = ("leads", "deals", "contacts", "tasks")
EntityType = Literal["leads", "deals", "contacts", "tasks"]


class SavedViewCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    entity_type: EntityType
    filters: dict[str, Any] = Field(default_factory=dict)
    sort: str | None = Field(default=None, max_length=120)
    is_default: bool = False

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("name must not be empty")
        return name


class SavedViewUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    filters: dict[str, Any] | None = None
    sort: str | None = Field(default=None, max_length=120)
    is_default: bool | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        name = value.strip()
        if not name:
            raise ValueError("name must not be empty")
        return name


class SavedViewOut(BaseModel):
    id: UUID
    organization_id: UUID
    owner_user_id: UUID
    name: str
    entity_type: str
    filters: dict[str, Any]
    sort: str | None
    is_default: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SavedViewListResponse(BaseModel):
    items: list[SavedViewOut]
    organization_id: UUID
