"""AI provider registry."""

from app.ai.base import AIProvider
from app.ai.demo import DemoAIProvider
from app.ai.ollama import OllamaAIProvider
from app.core.config import get_settings


def get_ai_provider() -> AIProvider:
    settings = get_settings()
    if settings.ai_provider.lower() == "ollama":
        return OllamaAIProvider(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
        )
    return DemoAIProvider()
