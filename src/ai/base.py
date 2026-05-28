"""Abstract base for multimodal AI clients used for UI heatmap analysis."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from ..config import AIProviderSettings


@dataclass
class AIAnalysisResult:
    provider: str
    model: str
    text: str
    raw: dict | None = None
    truncated: bool = False  # True if hit max_tokens / length limit
    finish_reason: str = ""


class BaseAIClient(ABC):
    name: str = "base"

    def __init__(self, settings: AIProviderSettings):
        self.settings = settings

    @abstractmethod
    def analyze(
        self,
        original_image: Path,
        overlay_image: Path,
        system_prompt: str,
        user_prompt: str,
    ) -> AIAnalysisResult:
        ...
