"""DeepGaze IIE Web UI Analyzer - entry point."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def _patch_stdio_for_windowed() -> None:
    """In PyInstaller --windowed (console=False) builds, sys.stdout and
    sys.stderr are None. Libraries that call .write() on them — notably
    torch.hub when loading pretrained DenseNet — crash with
    `AttributeError: 'NoneType' object has no attribute 'write'`.
    Replace them with /dev/null sinks so writes are absorbed silently."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8", buffering=1)
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8", buffering=1)


_patch_stdio_for_windowed()


def _enable_windows_hidpi() -> None:
    """Tell Windows this process is Per-Monitor-V2 DPI aware so Qt renders
    natively instead of being bitmap-stretched. MUST run before QApplication."""
    if os.name != "nt":
        return
    import ctypes
    # Per Monitor V2 (Windows 10 1703+); fall back to System-aware on older OS.
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except (AttributeError, OSError):
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass


def _set_windows_app_id() -> None:
    """Give the python process its own AppUserModelID so Windows taskbar
    groups us as a distinct app (with our icon) instead of lumping us
    under generic python.exe. Frozen exe doesn't need this — Explorer uses
    the exe path and embedded icon directly."""
    if os.name != "nt":
        return
    import ctypes
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "RolandChien.HeatLens.1"
        )
    except (AttributeError, OSError):
        pass


def _resolve_playwright_browsers() -> None:
    """Point Playwright at the user's writable Chromium directory.

    Frozen exe: %LOCALAPPDATA%/HeatLens/playwright-browsers/ — populated
    by the FirstRunDialog on first launch. Avoids Program Files since
    Playwright needs write access for browser updates.

    Source mode: %LOCALAPPDATA%/ms-playwright/ — standard playwright install.

    User override via PLAYWRIGHT_BROWSERS_PATH env var is always respected.
    """
    if os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
        return
    local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    if getattr(sys, "frozen", False):
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(
            Path(local_app_data) / "HeatLens" / "playwright-browsers"
        )
    else:
        global_path = Path(local_app_data) / "ms-playwright"
        if global_path.exists():
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(global_path)


_enable_windows_hidpi()
_set_windows_app_id()
_resolve_playwright_browsers()

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.config import ASSETS_DIR, ICON_PATH
from src.gui.first_run_dialog import FirstRunDialog
from src.gui.main_window import MainWindow
from src.gui.styles import APP_STYLESHEET
from src.setup import chromium_is_installed


def _load_bundled_fonts() -> None:
    """Register Space Grotesk + JetBrains Mono before QApplication uses them."""
    fonts_dir = ASSETS_DIR / "fonts"
    if not fonts_dir.exists():
        return
    for ttf in fonts_dir.glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(ttf))


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("HeatLens")
    app.setOrganizationName("Roland Chien")

    _load_bundled_fonts()
    app.setFont(QFont("Space Grotesk", 10))
    app.setStyleSheet(APP_STYLESHEET)

    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))

    # First-launch: Chromium missing → show download dialog before main window
    if not chromium_is_installed():
        dlg = FirstRunDialog()
        dlg.exec()
        # If user aborted with non-zero exit code we still proceed — capture
        # will simply fail and the user can retry. No need to hard-block.

    window = MainWindow()
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
