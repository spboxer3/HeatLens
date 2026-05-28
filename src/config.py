"""Runtime configuration: paths, defaults, API key loading."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

if getattr(sys, "frozen", False):
    # Frozen exe lives in Program Files / similar read-only location.
    # User-writable data (output, .env, Playwright browser cache) must go
    # to LOCALAPPDATA so non-admin processes can write there.
    ROOT = Path(sys.executable).resolve().parent
    _local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    USER_DATA_DIR = Path(_local_app) / "HeatLens"
else:
    ROOT = Path(__file__).resolve().parent.parent
    USER_DATA_DIR = ROOT  # source-mode: keep everything next to the repo

OUTPUT_DIR = USER_DATA_DIR / "output"
ENV_FILE = USER_DATA_DIR / ".env"

# Assets: source mode → repo/assets; frozen mode → bundled at sys._MEIPASS/assets
if getattr(sys, "frozen", False):
    _meipass = getattr(sys, "_MEIPASS", None)
    ASSETS_DIR = Path(_meipass) / "assets" if _meipass else ROOT / "_internal" / "assets"
else:
    ASSETS_DIR = ROOT / "assets"

ICON_PATH = ASSETS_DIR / "icon.ico"
ICON_PNG_PATH = ASSETS_DIR / "icon_256.png"  # 高解析來源,給 logo 在 GUI 內縮放使用

USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
load_dotenv(ENV_FILE, override=False)


@dataclass
class CaptureSettings:
    url: str = ""
    viewport_width: int = 1920
    viewport_height: int = 1080
    full_page: bool = True
    wait_until: str = "networkidle"  # load | domcontentloaded | networkidle
    nav_timeout_ms: int = 30000
    screenshot_timeout_ms: int = 30000
    scroll_to_bottom: bool = True
    user_agent: str = ""
    headless: bool = True
    custom_css: str = ""  # extra CSS injected before screenshot (e.g. hide cookie banner)


@dataclass
class SaliencySettings:
    max_side: int = 1280
    colormap: str = "jet"
    overlay_alpha: float = 0.55
    device: str = "auto"  # auto | cpu | cuda


@dataclass
class AIProviderSettings:
    provider: str = "openai"  # openai | gemini | claude
    api_key: str = ""
    model: str = ""
    base_url: str = ""  # custom API endpoint; blank = SDK default
    temperature: float = 0.4
    max_tokens: int = 8000
    timeout_s: int = 180


@dataclass
class AppConfig:
    capture: CaptureSettings = field(default_factory=CaptureSettings)
    saliency: SaliencySettings = field(default_factory=SaliencySettings)
    ai: AIProviderSettings = field(default_factory=AIProviderSettings)


PROVIDER_DEFAULT_MODELS = {
    "openai": os.getenv("OPENAI_MODEL", "gpt-4o"),
    "gemini": os.getenv("GEMINI_MODEL", "gemini-1.5-pro"),
    "claude": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6"),
}

PROVIDER_ENV_KEYS = {
    "openai": "OPENAI_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "claude": "ANTHROPIC_API_KEY",
}

PROVIDER_BASE_URL_ENV = {
    "openai": "OPENAI_BASE_URL",
    "gemini": "GEMINI_BASE_URL",
    "claude": "ANTHROPIC_BASE_URL",
}


def load_api_key(provider: str) -> str:
    env_key = PROVIDER_ENV_KEYS.get(provider, "")
    return os.getenv(env_key, "") if env_key else ""


def load_base_url(provider: str) -> str:
    env_key = PROVIDER_BASE_URL_ENV.get(provider, "")
    return os.getenv(env_key, "") if env_key else ""


def update_env_file(updates: dict[str, str], env_path: Path | None = None) -> Path:
    """更新 .env 檔:現有 key 就地改值、保留註解與順序、新 key 附加在最末。
    寫入後同步更新 os.environ 讓本進程立即生效。"""
    target = env_path or ENV_FILE
    target.parent.mkdir(parents=True, exist_ok=True)

    lines: list[str] = []
    if target.exists():
        lines = target.read_text(encoding="utf-8").splitlines()

    seen: set[str] = set()
    new_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            new_lines.append(line)
            continue
        key = stripped.split("=", 1)[0].strip()
        if key in updates:
            new_lines.append(f"{key}={updates[key]}")
            seen.add(key)
        else:
            new_lines.append(line)

    for key, value in updates.items():
        if key not in seen:
            new_lines.append(f"{key}={value}")

    text = "\n".join(new_lines)
    if not text.endswith("\n"):
        text += "\n"
    target.write_text(text, encoding="utf-8")

    for k, v in updates.items():
        os.environ[k] = v

    return target
