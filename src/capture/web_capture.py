"""Playwright-based full-page screenshot capture with JS rendering."""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from playwright.sync_api import (
    Error as PlaywrightError,
    TimeoutError as PlaywrightTimeout,
    sync_playwright,
)

from ..config import CaptureSettings


@dataclass
class CaptureResult:
    image_path: Path
    page_title: str
    final_url: str
    duration_s: float
    viewport: tuple[int, int]


ProgressFn = Callable[[str], None]


def _scroll_to_bottom(page, step: int = 800, pause_ms: int = 250) -> None:
    page.evaluate(
        """async ({step, pause}) => {
            await new Promise(resolve => {
                let total = 0;
                const timer = setInterval(() => {
                    const height = document.body.scrollHeight;
                    window.scrollBy(0, step);
                    total += step;
                    if (total >= height) {
                        clearInterval(timer);
                        window.scrollTo(0, 0);
                        resolve();
                    }
                }, pause);
            });
        }""",
        {"step": step, "pause": pause_ms},
    )


def _neutralize_fixed_elements(page) -> None:
    """Convert all position:fixed / sticky elements to absolute so they don't
    appear duplicated when Playwright stitches a full-page screenshot."""
    page.evaluate(
        """() => {
            for (const el of document.querySelectorAll('*')) {
                const cs = getComputedStyle(el);
                if (cs.position === 'fixed' || cs.position === 'sticky') {
                    el.style.setProperty('position', 'absolute', 'important');
                }
            }
        }"""
    )


def _inject_custom_css(page, css: str) -> None:
    """Inject a user-supplied <style> tag before screenshot (e.g. to hide
    cookie banners or persistent overlays)."""
    page.add_style_tag(content=css)


def capture_page(
    settings: CaptureSettings,
    output_path: Path,
    progress: Optional[ProgressFn] = None,
) -> CaptureResult:
    if not settings.url:
        raise ValueError("URL is required")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()

    def emit(msg: str) -> None:
        if progress:
            progress(msg)

    with sync_playwright() as pw:
        emit("Launching headless Chromium…")
        browser = pw.chromium.launch(headless=settings.headless)
        try:
            ctx_kwargs = {
                "viewport": {
                    "width": settings.viewport_width,
                    "height": settings.viewport_height,
                },
                "device_scale_factor": 1,
            }
            if settings.user_agent:
                ctx_kwargs["user_agent"] = settings.user_agent
            context = browser.new_context(**ctx_kwargs)
            context.set_default_navigation_timeout(settings.nav_timeout_ms)
            context.set_default_timeout(settings.nav_timeout_ms)
            page = context.new_page()

            emit(f"Navigating to {settings.url} …")
            try:
                page.goto(
                    settings.url,
                    wait_until=settings.wait_until,
                    timeout=settings.nav_timeout_ms,
                )
            except PlaywrightTimeout:
                emit("Navigation reached timeout — continuing with current state.")
            except PlaywrightError as exc:
                raise RuntimeError(f"Failed to load page: {exc}") from exc

            if settings.scroll_to_bottom and settings.full_page:
                emit("Scrolling to trigger lazy-loaded content…")
                try:
                    _scroll_to_bottom(page)
                except PlaywrightError as exc:
                    emit(f"Scroll script error (ignored): {exc}")

            emit("Neutralizing fixed/sticky elements…")
            try:
                _neutralize_fixed_elements(page)
            except PlaywrightError as exc:
                emit(f"Fixed-element neutralization failed (ignored): {exc}")

            if settings.custom_css and settings.custom_css.strip():
                emit("Injecting custom CSS…")
                try:
                    _inject_custom_css(page, settings.custom_css)
                except PlaywrightError as exc:
                    emit(f"Custom CSS injection failed (ignored): {exc}")

            emit("Capturing screenshot…")
            page.screenshot(
                path=str(output_path),
                full_page=settings.full_page,
                timeout=settings.screenshot_timeout_ms,
                type="png",
            )

            title = page.title() or ""
            final_url = page.url
            viewport = page.viewport_size or {
                "width": settings.viewport_width,
                "height": settings.viewport_height,
            }

            context.close()
        finally:
            browser.close()

    return CaptureResult(
        image_path=output_path,
        page_title=title,
        final_url=final_url,
        duration_s=time.time() - started,
        viewport=(viewport["width"], viewport["height"]),
    )
