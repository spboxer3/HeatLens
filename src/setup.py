"""First-launch dependency installer for Playwright Chromium.

The frozen exe bundles the Playwright Python package + Node driver but not
the Chromium browser binary (~300 MB). On a fresh machine this module
detects the missing browser and downloads it into a portable location
beside the exe (so different installs don't share state).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Optional


def get_browsers_dir() -> Path:
    """Where Chromium should live. Under %LOCALAPPDATA%\\HeatLens\\ for
    frozen installs (writable without admin), or the standard playwright
    user cache when running from source."""
    if getattr(sys, "frozen", False):
        from .config import USER_DATA_DIR
        return USER_DATA_DIR / "playwright-browsers"
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "ms-playwright"
    return Path.home() / ".cache" / "ms-playwright"


def chromium_is_installed(browsers_dir: Optional[Path] = None) -> bool:
    """Quick check: does a `chromium-*` subfolder exist in the target dir?"""
    target = browsers_dir or get_browsers_dir()
    if not target.exists():
        return False
    for child in target.iterdir():
        if child.is_dir() and child.name.startswith("chromium-"):
            return True
    return False


def install_chromium_subprocess(
    browsers_dir: Optional[Path] = None,
    on_line: Optional[callable] = None,
) -> int:
    """Spawn the Playwright Node driver to download Chromium into `browsers_dir`.

    `on_line(text)` is called for each stdout/stderr line so a GUI can stream
    progress. Returns the subprocess exit code (0 = success)."""
    from playwright._impl._driver import compute_driver_executable, get_driver_env

    target = browsers_dir or get_browsers_dir()
    target.mkdir(parents=True, exist_ok=True)

    driver_exe, driver_cli = compute_driver_executable()
    env = get_driver_env()
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(target)

    if on_line:
        on_line(f"Downloading Chromium to: {target}")
        on_line("This typically takes 2-5 minutes depending on network speed.")

    proc = subprocess.Popen(
        [str(driver_exe), str(driver_cli), "install", "chromium"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )

    if proc.stdout is not None:
        for line in proc.stdout:
            stripped = line.rstrip()
            if stripped and on_line:
                on_line(stripped)
    proc.wait()

    if proc.returncode == 0 and on_line:
        on_line("Chromium installed successfully.")
    elif on_line:
        on_line(f"Install failed with exit code {proc.returncode}")

    return proc.returncode
