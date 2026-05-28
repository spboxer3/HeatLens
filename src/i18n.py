"""Tiny i18n for the desktop app.

Two-locale string table (zh_TW + en) with a `t(key, **kwargs)` helper.
For zh_TW we keep tech terms that Taiwan users actually say in English
(API, URL, Timeout, Provider, Model, Endpoint, Token, Markdown,
Lazy-load, Headless, Viewport, JavaScript, Playwright, Chromium)
to avoid stiff academic translations.

Widgets register themselves via the helpers in `gui/main_window.py` so that
toggling the locale at runtime re-applies every label without restart.
"""
from __future__ import annotations

from typing import Literal

LocaleName = Literal["zh_TW", "en"]


_LOCALES: dict[str, dict[str, str]] = {
    "zh_TW": {
        # === TopBar ===
        "topbar.subtitle":     "顯著性驅動的網頁優化工作室",
        "btn.run":             "分析此頁面",
        "btn.rerun_ai":        "僅重跑 AI",
        "btn.open_output":     "開啟 output 資料夾",
        "btn.theme_to_dark":   "☾ 深色",
        "btn.theme_to_light":  "☀ 淺色",
        "btn.lang_label_en":   "EN",
        "btn.lang_label_zh":   "中文",
        "tooltip.theme":       "切換淺色 / 深色主題 (Ctrl+T)",
        "tooltip.lang":        "切換語言 / Toggle language (Ctrl+L)",
        "tooltip.collapse":    "收合 / 展開側欄 (Ctrl+1 / Ctrl+2)",

        # === Status / Progress ===
        "status.ready":           "就緒",
        "status.starting":        "啟動中…",
        "status.theme_saved":     "主題切換:{theme}(設定已記住,下次開啟自動套用)",
        "status.lang_saved":      "語言切換:{lang}(設定已記住)",
        "status.copied":          "已複製到剪貼簿(含 Markdown 標記)",
        "status.saved_env":       "已儲存 {count} 個欄位到 {file}",
        "status.saved_path":      "已儲存:{path}",
        "progress.capturing":     "正在抓取網頁 (Playwright 渲染中)…",
        "progress.capture_done":  "網頁截圖完成",
        "progress.saliency":      "DeepGaze IIE 推論顯著性熱點圖…",
        "progress.saliency_done": "熱點圖完成",
        "progress.ai_calling":    "傳送至 {provider} 進行 UI 優化分析…",
        "progress.ai_done":       "AI 分析完成",
        "progress.done":          "完成",
        "progress.failed":        "失敗",

        # === Section headers ===
        "section.capture":      "Capture",
        "section.saliency":     "Saliency · DeepGaze IIE",
        "section.ai":           "AI Reviewer",
        "section.view":         "View",
        "section.ai_analysis":  "AI Analysis",
        "section.run_log":      "Run Log",

        # === Capture fields ===
        "field.url":           "目標網址",
        "field.viewport_w":    "Viewport 寬度 (px)",
        "field.viewport_h":    "Viewport 高度 (px)",
        "field.wait_until":    "Wait until",
        "field.nav_timeout":   "Navigation timeout(秒)",
        "field.shot_timeout":  "Screenshot timeout(秒)",
        "field.user_agent":    "User-Agent(選填)",
        "check.full_page":     "整頁截圖",
        "check.scroll_lazy":   "自動捲動觸發 lazy-load",
        "check.headless":      "Headless 模式",
        "check.custom_css":    "啟用自訂 CSS 注入(隱藏 cookie banner / 浮動 widget)",
        "placeholder.url":     "https://example.com/landing",
        "placeholder.ua":      "留空使用 Playwright 預設",
        "placeholder.custom_css": "例:.cookie-banner { display: none !important }\n#chat-widget { display: none !important }",

        # === Saliency ===
        "field.max_side":  "Max side (px)",
        "field.alpha":     "Overlay alpha",
        "field.device":    "運算裝置",
        "field.colormap":  "Colormap",
        "hint.saliency":   "提示:整頁截圖會先依 max side 等比縮放再推論,輸出熱點圖會再放大回原始解析度疊加。",

        # === AI ===
        "check.enable_ai":          "啟用 AI 分析(預設關閉,只跑截圖 + 熱點圖)",
        "field.provider":           "Provider",
        "field.model":              "Model",
        "field.api_key":            "API Key",
        "field.base_url":           "Base URL(選填,自訂 endpoint / 代理)",
        "field.temperature":        "Temperature",
        "field.max_tokens":         "Max tokens",
        "field.ai_timeout":         "Timeout(秒)",
        "field.extra_context":      "額外背景(選填)",
        "placeholder.api_key":      "若填寫 .env 可自動帶入",
        "placeholder.base_url":     "空白 = SDK 預設;例 https://api.example.com/v1",
        "placeholder.extra_context":"例:主要目標族群 / 關鍵 CTA / 業務目標",
        "btn.save_env":             "儲存到 .env",
        "tooltip.save_env":         "把目前 provider 的 API Key / Model / Base URL 寫入 .env\n"
                                    "其他 provider 的設定保留不動,下次開啟自動帶入",

        # === Center viewer ===
        "btn.fit":      "Fit",
        "btn.zoom_100": "100%",
        "seg.original": "Original",
        "seg.heatmap":  "Heatmap",
        "seg.overlay":  "Overlay",
        "viewer.empty": "尚未產生畫面 — 在左側輸入網址後按「分析此頁面」",

        # === AI output ===
        "ai.empty_meta":   "尚未呼叫 AI",
        "ai.calling_meta": "呼叫中:{provider} / {model}",
        "ai.done_meta":    "{provider} · {model}  ·  {chars:,} chars",
        "ai.truncated":    "  ⚠ 輸出被截斷 (finish={reason}) — 請加大 Max tokens 後重跑「僅重跑 AI」",
        "ai.placeholder":  "AI 分析報告會出現在這裡。整體流程:\n"
                           "1. Playwright 抓網頁 → 2. DeepGaze IIE 算熱點 → 3. AI 比對給優化建議。",
        "btn.copy":        "複製",
        "btn.export_md":   "匯出 Markdown",

        # === Image meta ===
        "image.meta_line": "{title}  ·  {url}  ·  Viewport {w}×{h}  ·  {dur}s",

        # === First-run setup ===
        "setup.title":   "HeatLens 首次設定",
        "setup.heading": "正在下載 Chromium 瀏覽器",
        "setup.body":    "HeatLens 需要 Chromium 才能抓取網頁。\n第一次啟動會自動下載約 300 MB,完成後不會再下載。",
        "setup.close":   "關閉並繼續",

        # === Dialogs ===
        "dlg.missing_url_title":      "缺少網址",
        "dlg.missing_url_body":       "請先輸入要分析的網頁網址。",
        "dlg.missing_key_title":      "缺少 API Key",
        "dlg.missing_key_body":       "已勾選啟用 AI 分析,但 {provider} 的 API Key 未設定。"
                                       "請在 .env 或 GUI 中填寫,或取消勾選只跑截圖 + 熱點圖。",
        "dlg.no_heatmap_title":       "尚未產生熱點圖",
        "dlg.no_heatmap_body":        "請先完整跑一次分析。",
        "dlg.running_title":          "正在執行",
        "dlg.running_body":           "目前已有分析在執行中。",
        "dlg.failed_title":           "分析失敗",
        "dlg.unknown_provider":       "無法判斷 provider:{provider}",
        "dlg.nothing_to_save_title":  "沒有可儲存的內容",
        "dlg.nothing_to_save_body":   "API Key / Model / Base URL 都空白,不必寫入 .env。",
        "dlg.save_failed_title":      "寫入失敗",
        "dlg.save_failed_body":       "無法寫入 .env:{err}",
        "dlg.env_saved_title":        "已儲存到 .env",
        "dlg.env_saved_body":         "已寫入:{keys}\n\n位置:{path}\n\n"
                                       "其他 provider 設定保留不動。下次開啟程式會自動帶入。",
        "dlg.no_content_title":       "沒有內容",
        "dlg.no_content_body":        "AI 分析結果是空的。",
        "dlg.export_md_caption":      "匯出 Markdown",
    },

    "en": {
        # === TopBar ===
        "topbar.subtitle":     "Saliency-driven web optimization studio",
        "btn.run":             "Analyze Page",
        "btn.rerun_ai":        "Re-run AI only",
        "btn.open_output":     "Open output folder",
        "btn.theme_to_dark":   "☾ Dark",
        "btn.theme_to_light":  "☀ Light",
        "btn.lang_label_en":   "EN",
        "btn.lang_label_zh":   "中文",
        "tooltip.theme":       "Toggle light / dark theme (Ctrl+T)",
        "tooltip.lang":        "Toggle language / 切換語言 (Ctrl+L)",
        "tooltip.collapse":    "Collapse / expand panel (Ctrl+1 / Ctrl+2)",

        # === Status / Progress ===
        "status.ready":           "Ready",
        "status.starting":        "Starting…",
        "status.theme_saved":     "Theme switched: {theme} (preference saved)",
        "status.lang_saved":      "Language switched: {lang} (preference saved)",
        "status.copied":          "Copied to clipboard (with Markdown)",
        "status.saved_env":       "Saved {count} fields to {file}",
        "status.saved_path":      "Saved: {path}",
        "progress.capturing":     "Capturing page (Playwright rendering)…",
        "progress.capture_done":  "Screenshot done",
        "progress.saliency":      "DeepGaze IIE inferring saliency heatmap…",
        "progress.saliency_done": "Heatmap done",
        "progress.ai_calling":    "Sending to {provider} for UI analysis…",
        "progress.ai_done":       "AI analysis done",
        "progress.done":          "Done",
        "progress.failed":        "Failed",

        # === Section headers ===
        "section.capture":      "Capture",
        "section.saliency":     "Saliency · DeepGaze IIE",
        "section.ai":           "AI Reviewer",
        "section.view":         "View",
        "section.ai_analysis":  "AI Analysis",
        "section.run_log":      "Run Log",

        # === Capture ===
        "field.url":           "Target URL",
        "field.viewport_w":    "Viewport Width (px)",
        "field.viewport_h":    "Viewport Height (px)",
        "field.wait_until":    "Wait until",
        "field.nav_timeout":   "Navigation timeout (s)",
        "field.shot_timeout":  "Screenshot timeout (s)",
        "field.user_agent":    "User-Agent (optional)",
        "check.full_page":     "Full-page screenshot",
        "check.scroll_lazy":   "Auto-scroll to trigger lazy-load",
        "check.headless":      "Headless mode",
        "check.custom_css":    "Inject custom CSS (hide cookie banner / floating widgets)",
        "placeholder.url":     "https://example.com/landing",
        "placeholder.ua":      "Leave blank to use Playwright default",
        "placeholder.custom_css": "e.g. .cookie-banner { display: none !important }\n#chat-widget { display: none !important }",

        # === Saliency ===
        "field.max_side":  "Max side (px)",
        "field.alpha":     "Overlay alpha",
        "field.device":    "Compute device",
        "field.colormap":  "Colormap",
        "hint.saliency":   "Tip: full-page screenshots are scaled to max side before inference, "
                           "then the heatmap is rescaled back to the original resolution for overlay.",

        # === AI ===
        "check.enable_ai":          "Enable AI analysis (off by default — runs capture + heatmap only)",
        "field.provider":           "Provider",
        "field.model":              "Model",
        "field.api_key":            "API Key",
        "field.base_url":           "Base URL (optional, custom endpoint / proxy)",
        "field.temperature":        "Temperature",
        "field.max_tokens":         "Max tokens",
        "field.ai_timeout":         "Timeout (s)",
        "field.extra_context":      "Extra context (optional)",
        "placeholder.api_key":      "Auto-populated from .env if set",
        "placeholder.base_url":     "Blank = SDK default; e.g. https://api.example.com/v1",
        "placeholder.extra_context":"e.g. target audience / key CTA / business goals",
        "btn.save_env":             "Save to .env",
        "tooltip.save_env":         "Write current provider's API Key / Model / Base URL to .env.\n"
                                    "Other providers' settings are preserved. Auto-loaded on next launch.",

        # === Center viewer ===
        "btn.fit":      "Fit",
        "btn.zoom_100": "100%",
        "seg.original": "Original",
        "seg.heatmap":  "Heatmap",
        "seg.overlay":  "Overlay",
        "viewer.empty": "No image yet — enter a URL on the left and click Analyze",

        # === AI output ===
        "ai.empty_meta":   "AI not invoked yet",
        "ai.calling_meta": "Calling: {provider} / {model}",
        "ai.done_meta":    "{provider} · {model}  ·  {chars:,} chars",
        "ai.truncated":    "  ⚠ Output truncated (finish={reason}) — increase Max tokens and re-run AI",
        "ai.placeholder":  "AI analysis will appear here.\n"
                           "1. Playwright captures page → 2. DeepGaze IIE computes heatmap → 3. AI gives suggestions.",
        "btn.copy":        "Copy",
        "btn.export_md":   "Export Markdown",

        # === Image meta ===
        "image.meta_line": "{title}  ·  {url}  ·  viewport {w}×{h}  ·  {dur}s",

        # === First-run setup ===
        "setup.title":   "HeatLens First-time Setup",
        "setup.heading": "Downloading Chromium browser",
        "setup.body":    "HeatLens needs Chromium to capture webpages.\nA one-time ~300 MB download starts automatically.",
        "setup.close":   "Close and continue",

        # === Dialogs ===
        "dlg.missing_url_title":      "Missing URL",
        "dlg.missing_url_body":       "Please enter a URL to analyze.",
        "dlg.missing_key_title":      "Missing API Key",
        "dlg.missing_key_body":       "AI analysis is enabled but no API Key is set for {provider}. "
                                       "Set it in .env or in the GUI, or uncheck AI to run capture + heatmap only.",
        "dlg.no_heatmap_title":       "No heatmap yet",
        "dlg.no_heatmap_body":        "Run a full analysis first.",
        "dlg.running_title":          "In progress",
        "dlg.running_body":           "An analysis is already running.",
        "dlg.failed_title":           "Analysis failed",
        "dlg.unknown_provider":       "Unknown provider: {provider}",
        "dlg.nothing_to_save_title":  "Nothing to save",
        "dlg.nothing_to_save_body":   "API Key / Model / Base URL are all blank.",
        "dlg.save_failed_title":      "Save failed",
        "dlg.save_failed_body":       "Could not write .env: {err}",
        "dlg.env_saved_title":        "Saved to .env",
        "dlg.env_saved_body":         "Wrote: {keys}\n\nLocation: {path}\n\n"
                                       "Other providers' settings are preserved. Auto-loaded next launch.",
        "dlg.no_content_title":       "No content",
        "dlg.no_content_body":        "AI analysis is empty.",
        "dlg.export_md_caption":      "Export Markdown",
    },
}


_current_locale: str = "zh_TW"


def available_locales() -> list[str]:
    return list(_LOCALES.keys())


def current_locale() -> str:
    return _current_locale


def set_locale(name: str) -> None:
    global _current_locale
    if name in _LOCALES:
        _current_locale = name


def t(key: str, **kwargs) -> str:
    """Translate a key. Falls back to en, then to the key itself."""
    table = _LOCALES.get(_current_locale, {})
    text = table.get(key)
    if text is None:
        text = _LOCALES["en"].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def locale_display_name(locale: str) -> str:
    return {"zh_TW": "繁體中文", "en": "English"}.get(locale, locale)
