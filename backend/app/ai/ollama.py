"""Optional Ollama adapter — local free models only; falls back to DemoAIProvider."""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from app.ai.base import AIProvider, AIRequest, AIResponse
from app.ai.demo import DemoAIProvider

logger = logging.getLogger(__name__)


class OllamaAIProvider(AIProvider):
    """
    Local Ollama adapter.

    Attempts a short generate call; on missing Ollama, timeout, or invalid JSON,
    falls back to DemoAIProvider so demos always work without paid APIs.
    """

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self._fallback = DemoAIProvider()

    async def _ping(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception:
            return False

    async def _generate_json(self, prompt: str) -> dict[str, Any] | None:
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "format": "json",
                    },
                )
                if response.status_code != 200:
                    logger.info(
                        "Ollama generate HTTP %s — falling back to demo",
                        response.status_code,
                    )
                    return None
                raw = response.json().get("response") or ""
                return json.loads(raw) if raw else None
        except Exception as exc:
            logger.info("Ollama generate failed (%s) — using demo fallback", exc)
            return None

    async def lead_brief(self, request: AIRequest) -> AIResponse:
        fallback = await self._fallback.lead_brief(request)
        if not await self._ping():
            fallback.result["provider"] = "demo-fallback"
            fallback.explanation += " Ollama unreachable; used DemoAIProvider."
            return fallback

        context = request.input.get("context") or {}
        prompt = (
            "You are a CRM assistant. Summarize this lead for a sales rep. "
            "Return JSON with keys summary (string) and key_points (string array). "
            f"Context: {json.dumps(context)[:4000]}"
        )
        parsed = await self._generate_json(prompt)
        if not parsed or not isinstance(parsed.get("summary"), str):
            fallback.result["provider"] = "ollama-fallback"
            fallback.explanation += (
                f" Ollama ({self.model}) returned unusable output; used demo content."
            )
            return fallback

        key_points = parsed.get("key_points")
        if not isinstance(key_points, list):
            key_points = fallback.result.get("key_points", [])

        return AIResponse(
            result={
                "summary": parsed["summary"],
                "key_points": [str(p) for p in key_points][:8],
                "provider": "ollama",
                "lead_id": fallback.result.get("lead_id"),
            },
            explanation=f"Local Ollama ({self.model}) lead brief. Labeled AI content.",
            sources=fallback.sources,
            requires_confirmation=False,
        )

    async def follow_up_draft(self, request: AIRequest) -> AIResponse:
        fallback = await self._fallback.follow_up_draft(request)
        # Always force draft-only semantics
        fallback.result["auto_sent"] = False
        fallback.requires_confirmation = True

        if not await self._ping():
            fallback.result["provider"] = "demo-fallback"
            fallback.explanation += " Ollama unreachable; used DemoAIProvider draft."
            return fallback

        objective = request.input.get("objective", "check in")
        context = request.input.get("context") or {}
        prompt = (
            "Draft a short CRM follow-up email. Never claim it was sent. "
            "Return JSON with keys subject and body. "
            f"Objective: {objective}. Context: {json.dumps(context)[:3000]}"
        )
        parsed = await self._generate_json(prompt)
        if not parsed or not isinstance(parsed.get("body"), str):
            fallback.result["provider"] = "ollama-fallback"
            return fallback

        return AIResponse(
            result={
                "subject": str(parsed.get("subject") or fallback.result["subject"]),
                "body": parsed["body"],
                "tone": request.input.get("tone") or "professional",
                "provider": "ollama",
                "lead_id": fallback.result.get("lead_id"),
                "auto_sent": False,
            },
            explanation=(
                f"Local Ollama ({self.model}) draft only. "
                "User must edit/copy; never auto-sent."
            ),
            sources=fallback.sources,
            requires_confirmation=True,
        )

    async def next_actions(self, request: AIRequest) -> AIResponse:
        # Ranking stays rules-first via API-supplied items; Ollama only labels provider.
        response = await self._fallback.next_actions(request)
        available = await self._ping()
        response.result["provider"] = "ollama" if available else "demo-fallback"
        suffix = (
            f" (Ollama {self.model} available for optional enrichment)."
            if available
            else " (Ollama unreachable; demo/rules path)."
        )
        response.explanation = f"Rules-first Next-best-action Inbox{suffix}"
        response.requires_confirmation = True
        return response
