"""Optional Ollama adapter stub — local free models only; falls back to demo."""

import logging

from app.ai.base import AIProvider, AIRequest, AIResponse
from app.ai.demo import DemoAIProvider

logger = logging.getLogger(__name__)


class OllamaAIProvider(AIProvider):
    """
    Skeleton adapter for local Ollama.

    Live HTTP inference is not wired in this scaffold. Methods fall back to
    DemoAIProvider so demos work when Ollama is missing or unreachable.
    """

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self._fallback = DemoAIProvider()

    async def lead_brief(self, request: AIRequest) -> AIResponse:
        logger.info(
            "Ollama lead_brief stub (model=%s url=%s) — using demo fallback",
            self.model,
            self.base_url,
        )
        response = await self._fallback.lead_brief(request)
        response.result["provider"] = "ollama-stub"
        response.explanation = (
            f"Ollama adapter stub ({self.model}). Live inference Coming Soon; "
            "returned deterministic demo content."
        )
        return response

    async def follow_up_draft(self, request: AIRequest) -> AIResponse:
        logger.info("Ollama follow_up_draft stub — using demo fallback")
        response = await self._fallback.follow_up_draft(request)
        response.result["provider"] = "ollama-stub"
        response.explanation = (
            f"Ollama adapter stub ({self.model}). Draft only; never auto-sent."
        )
        return response

    async def next_actions(self, request: AIRequest) -> AIResponse:
        logger.info("Ollama next_actions stub — using demo fallback")
        response = await self._fallback.next_actions(request)
        response.result["provider"] = "ollama-stub"
        response.explanation = (
            f"Ollama adapter stub ({self.model}). Ranking remains rule/demo based."
        )
        return response
