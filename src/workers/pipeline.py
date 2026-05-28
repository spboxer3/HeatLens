"""Background pipeline worker: capture → saliency → AI analysis."""
from __future__ import annotations

import time
import traceback
from copy import deepcopy
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QThread, Signal

from ..ai.factory import build_client
from ..ai.prompt import build_user_prompt, system_prompt
from ..capture.web_capture import capture_page
from ..config import AppConfig, OUTPUT_DIR
from ..i18n import t
from ..saliency.deepgaze_model import DeepGazeIIEModel


def _sanitize_stem(url: str) -> str:
    safe = "".join(c if c.isalnum() else "_" for c in url)
    return safe[:80] or "page"


class AnalyzerWorker(QThread):
    progress = Signal(str, int)
    log_line = Signal(str)
    stage_capture = Signal(dict)
    stage_saliency = Signal(dict)
    stage_ai = Signal(dict)
    finished_ok = Signal(dict)
    failed = Signal(str)

    def __init__(
        self,
        config: AppConfig,
        run_capture: bool = True,
        run_saliency: bool = True,
        run_ai: bool = True,
        existing_screenshot: Optional[Path] = None,
        existing_overlay: Optional[Path] = None,
        extra_context: str = "",
        parent=None,
    ):
        super().__init__(parent)
        self.config = deepcopy(config)
        self.run_capture = run_capture
        self.run_saliency = run_saliency
        self.run_ai = run_ai
        self.existing_screenshot = existing_screenshot
        self.existing_overlay = existing_overlay
        self.extra_context = extra_context
        self._saliency_model: Optional[DeepGazeIIEModel] = None

    def run(self) -> None:
        try:
            self._run_inner()
        except Exception as exc:  # noqa: BLE001 — top-level reporter
            self.log_line.emit(f"[ERROR] {exc}")
            self.log_line.emit(traceback.format_exc())
            self.failed.emit(str(exc))

    def _run_inner(self) -> None:
        ts = time.strftime("%Y%m%d_%H%M%S")
        stem = f"{ts}_{_sanitize_stem(self.config.capture.url or 'local')}"
        screenshot_path: Optional[Path] = self.existing_screenshot
        overlay_path: Optional[Path] = self.existing_overlay
        page_url = self.config.capture.url

        if self.run_capture:
            self.progress.emit(t("progress.capturing"), -1)
            self.log_line.emit(f"capture: URL={self.config.capture.url}")
            screenshot_path = OUTPUT_DIR / f"{stem}_screenshot.png"
            result = capture_page(
                self.config.capture,
                screenshot_path,
                progress=lambda m: self.log_line.emit(f"capture: {m}"),
            )
            self.stage_capture.emit(
                {
                    "image_path": str(result.image_path),
                    "page_title": result.page_title,
                    "final_url": result.final_url,
                    "duration_s": round(result.duration_s, 2),
                    "viewport": result.viewport,
                }
            )
            self.progress.emit(t("progress.capture_done"), 33)
            page_url = result.final_url
            self.log_line.emit(
                f"capture: ✓ {result.viewport[0]}x{result.viewport[1]} in {result.duration_s:.1f}s"
            )

        if screenshot_path is None or not Path(screenshot_path).exists():
            raise RuntimeError("No screenshot available for saliency analysis.")

        if self.run_saliency:
            self.progress.emit(t("progress.saliency"), -1)
            self.log_line.emit("saliency: loading DeepGaze IIE …")
            self._saliency_model = DeepGazeIIEModel(self.config.saliency)
            sal_result = self._saliency_model.analyze(
                Path(screenshot_path),
                OUTPUT_DIR,
                stem,
                viewport_height=self.config.capture.viewport_height,
            )
            overlay_path = sal_result.overlay_path
            self.stage_saliency.emit(
                {
                    "heatmap_path": str(sal_result.saliency_path),
                    "overlay_path": str(sal_result.overlay_path),
                    "inference_size": sal_result.inference_size,
                    "device": sal_result.device,
                    "viewport_count": sal_result.viewport_count,
                }
            )
            self.progress.emit(t("progress.saliency_done"), 66)
            self.log_line.emit(
                f"saliency: ✓ device={sal_result.device} "
                f"viewports={sal_result.viewport_count} "
                f"infer_size={sal_result.inference_size}"
            )

        if self.run_ai:
            if overlay_path is None or not Path(overlay_path).exists():
                raise RuntimeError("Overlay image not available for AI analysis.")
            self.progress.emit(
                t("progress.ai_calling", provider=self.config.ai.provider.upper()), -1
            )
            client = build_client(self.config.ai)
            self.log_line.emit(
                f"ai: provider={self.config.ai.provider} model={self.config.ai.model}"
            )
            user_prompt = build_user_prompt(
                page_url=page_url, extra_context=self.extra_context
            )
            ai_result = client.analyze(
                Path(screenshot_path),
                Path(overlay_path),
                system_prompt(),
                user_prompt,
            )
            self.stage_ai.emit(
                {
                    "provider": ai_result.provider,
                    "model": ai_result.model,
                    "text": ai_result.text,
                    "truncated": ai_result.truncated,
                    "finish_reason": ai_result.finish_reason,
                }
            )
            self.progress.emit(t("progress.ai_done"), 100)
            self.log_line.emit("ai: ✓ analysis received")

        self.finished_ok.emit(
            {
                "screenshot_path": str(screenshot_path) if screenshot_path else "",
                "overlay_path": str(overlay_path) if overlay_path else "",
            }
        )
