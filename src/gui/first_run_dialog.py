"""First-launch setup dialog — downloads Playwright Chromium with a progress
log so the user knows the app is doing something (the download is ~300 MB
and takes minutes).

Shown automatically on first launch when no Chromium is detected; user
cannot skip (without it, capture would fail). On success the dialog
closes and the main window proceeds.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QThread, Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from ..i18n import t
from ..setup import get_browsers_dir, install_chromium_subprocess


class _ChromiumInstallWorker(QObject):
    line = Signal(str)
    finished_ok = Signal(int)  # exit code

    def run(self) -> None:
        code = install_chromium_subprocess(on_line=self.line.emit)
        self.finished_ok.emit(code)


class FirstRunDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(t("setup.title"))
        self.setMinimumSize(600, 380)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        heading = QLabel(t("setup.heading"))
        heading.setStyleSheet("font-size: 18px; font-weight: 700;")
        layout.addWidget(heading)

        body = QLabel(t("setup.body"))
        body.setWordWrap(True)
        layout.addWidget(body)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # indeterminate
        self.progress.setFixedHeight(8)
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setObjectName("RunLog")
        layout.addWidget(self.log, stretch=1)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.close_btn = QPushButton(t("setup.close"))
        self.close_btn.setProperty("class", "SecondaryButton")
        self.close_btn.setEnabled(False)
        self.close_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.close_btn)
        layout.addLayout(btn_row)

        self._exit_code: int = -1
        self._thread = QThread(self)
        self._worker = _ChromiumInstallWorker()
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.line.connect(self._append_log)
        self._worker.finished_ok.connect(self._on_done)
        self._thread.start()

    def _append_log(self, line: str) -> None:
        self.log.appendPlainText(line)

    def _on_done(self, code: int) -> None:
        self._exit_code = code
        self.progress.setRange(0, 100)
        self.progress.setValue(100)
        self.close_btn.setEnabled(True)
        self._thread.quit()

    def exit_code(self) -> int:
        return self._exit_code

    def closeEvent(self, event) -> None:
        if self._thread.isRunning():
            event.ignore()
            return
        super().closeEvent(event)
