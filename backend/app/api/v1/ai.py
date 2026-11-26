"""AI endpoints — DemoAIProvider / Ollama stub only."""

from fastapi import APIRouter, Depends

from app.ai import get_ai_provider
from app.ai.base import AIProvider, AIRequest, AIResponse

router = APIRouter()


def provider_dep() -> AIProvider:
    return get_ai_provider()


@router.post("/lead-brief", response_model=AIResponse)
async def lead_brief(
    body: AIRequest,
    provider: AIProvider = Depends(provider_dep),
) -> AIResponse:
    return await provider.lead_brief(body)


@router.post("/follow-up-draft", response_model=AIResponse)
async def follow_up_draft(
    body: AIRequest,
    provider: AIProvider = Depends(provider_dep),
) -> AIResponse:
    return await provider.follow_up_draft(body)


@router.post("/next-actions", response_model=AIResponse)
async def next_actions(
    body: AIRequest,
    provider: AIProvider = Depends(provider_dep),
) -> AIResponse:
    return await provider.next_actions(body)
