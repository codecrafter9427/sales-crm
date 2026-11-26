"""AIProvider interface — typed stubs for CRM AI features."""

from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AISource(BaseModel):
    type: str
    id: str
    label: str


class AIResponse(BaseModel):
    result: dict[str, Any]
    explanation: str
    sources: list[AISource] = Field(default_factory=list)
    requires_confirmation: bool = True


class AIRequest(BaseModel):
    input: dict[str, Any] = Field(default_factory=dict)
    context_ids: list[UUID] = Field(default_factory=list)
    options: dict[str, Any] = Field(default_factory=dict)


class AIProvider(ABC):
    """Swappable AI backend. Business mutations require human confirmation."""

    @abstractmethod
    async def lead_brief(self, request: AIRequest) -> AIResponse:
        ...

    @abstractmethod
    async def follow_up_draft(self, request: AIRequest) -> AIResponse:
        ...

    @abstractmethod
    async def next_actions(self, request: AIRequest) -> AIResponse:
        ...
