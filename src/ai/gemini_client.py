"""Google Gemini multimodal client."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from .base import AIAnalysisResult, BaseAIClient


class GeminiClient(BaseAIClient):
    name = "gemini"

    def analyze(
        self,
        original_image: Path,
        overlay_image: Path,
        system_prompt: str,
        user_prompt: str,
    ) -> AIAnalysisResult:
        try:
            import google.generativeai as genai
        except ImportError as exc:
            raise RuntimeError(
                "google-generativeai not installed (pip install google-generativeai)"
            ) from exc
        if not self.settings.api_key:
            raise RuntimeError("Gemini API key is empty.")

        configure_kwargs = {"api_key": self.settings.api_key}
        if self.settings.base_url:
            configure_kwargs["client_options"] = {"api_endpoint": self.settings.base_url}
        genai.configure(**configure_kwargs)
        model_name = self.settings.model or "gemini-1.5-pro"
        model = genai.GenerativeModel(
            model_name=model_name,
            system_instruction=system_prompt,
            generation_config={
                "temperature": self.settings.temperature,
                "max_output_tokens": self.settings.max_tokens,
            },
        )
        with Image.open(original_image) as original, Image.open(overlay_image) as overlay:
            original.load()
            overlay.load()
            response = model.generate_content(
                [user_prompt, original.copy(), overlay.copy()],
                request_options={"timeout": self.settings.timeout_s},
            )
        text = getattr(response, "text", "") or ""
        finish = ""
        truncated = False
        try:
            cand = response.candidates[0]
            finish = str(getattr(cand, "finish_reason", "")).lower()
            truncated = "max_tokens" in finish
        except (AttributeError, IndexError):
            pass
        return AIAnalysisResult(
            provider=self.name,
            model=model_name,
            text=text,
            raw=None,
            truncated=truncated,
            finish_reason=finish,
        )
