"""OpenAI multimodal client (GPT-4o, GPT-4-turbo)."""
from __future__ import annotations

from pathlib import Path

from ..utils.image_utils import encode_image_b64
from .base import AIAnalysisResult, BaseAIClient


class OpenAIClient(BaseAIClient):
    name = "openai"

    def analyze(
        self,
        original_image: Path,
        overlay_image: Path,
        system_prompt: str,
        user_prompt: str,
    ) -> AIAnalysisResult:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("openai SDK not installed (pip install openai)") from exc
        if not self.settings.api_key:
            raise RuntimeError("OpenAI API key is empty.")

        client_kwargs = {
            "api_key": self.settings.api_key,
            "timeout": self.settings.timeout_s,
        }
        if self.settings.base_url:
            client_kwargs["base_url"] = self.settings.base_url
        client = OpenAI(**client_kwargs)
        b64_original = encode_image_b64(original_image)
        b64_overlay = encode_image_b64(overlay_image)
        model = self.settings.model or "gpt-4o"

        response = client.chat.completions.create(
            model=model,
            temperature=self.settings.temperature,
            max_tokens=self.settings.max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{b64_original}",
                                "detail": "high",
                            },
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{b64_overlay}",
                                "detail": "high",
                            },
                        },
                    ],
                },
            ],
        )
        choice = response.choices[0]
        text = choice.message.content or ""
        finish = (choice.finish_reason or "").lower()
        return AIAnalysisResult(
            provider=self.name,
            model=model,
            text=text,
            raw=response.model_dump(),
            truncated=(finish == "length"),
            finish_reason=finish,
        )
