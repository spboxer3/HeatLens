"""Anthropic Claude multimodal client."""
from __future__ import annotations

from pathlib import Path

from ..utils.image_utils import encode_image_b64
from .base import AIAnalysisResult, BaseAIClient


class ClaudeClient(BaseAIClient):
    name = "claude"

    def analyze(
        self,
        original_image: Path,
        overlay_image: Path,
        system_prompt: str,
        user_prompt: str,
    ) -> AIAnalysisResult:
        try:
            import anthropic
        except ImportError as exc:
            raise RuntimeError("anthropic SDK not installed (pip install anthropic)") from exc
        if not self.settings.api_key:
            raise RuntimeError("Anthropic API key is empty.")

        client_kwargs = {
            "api_key": self.settings.api_key,
            "timeout": self.settings.timeout_s,
        }
        if self.settings.base_url:
            client_kwargs["base_url"] = self.settings.base_url
        client = anthropic.Anthropic(**client_kwargs)
        b64_original = encode_image_b64(original_image)
        b64_overlay = encode_image_b64(overlay_image)
        model = self.settings.model or "claude-sonnet-4-6"

        message = client.messages.create(
            model=model,
            max_tokens=self.settings.max_tokens,
            temperature=self.settings.temperature,
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_prompt},
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": b64_original,
                            },
                        },
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": b64_overlay,
                            },
                        },
                    ],
                }
            ],
        )
        text = "".join(part.text for part in message.content if getattr(part, "type", "") == "text")
        stop_reason = (getattr(message, "stop_reason", "") or "").lower()
        return AIAnalysisResult(
            provider=self.name,
            model=model,
            text=text,
            raw=message.model_dump(),
            truncated=(stop_reason == "max_tokens"),
            finish_reason=stop_reason,
        )
