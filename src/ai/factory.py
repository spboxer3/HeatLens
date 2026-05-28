"""Factory for AI provider clients."""
from __future__ import annotations

from ..config import AIProviderSettings
from .base import BaseAIClient
from .claude_client import ClaudeClient
from .gemini_client import GeminiClient
from .openai_client import OpenAIClient

_REGISTRY: dict[str, type[BaseAIClient]] = {
    "openai": OpenAIClient,
    "gemini": GeminiClient,
    "claude": ClaudeClient,
}


def build_client(settings: AIProviderSettings) -> BaseAIClient:
    provider = (settings.provider or "openai").lower()
    cls = _REGISTRY.get(provider)
    if cls is None:
        raise ValueError(f"Unknown provider: {settings.provider}")
    return cls(settings)
