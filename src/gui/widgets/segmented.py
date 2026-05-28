"""Segmented control: pill row with one active button.
Visual styling lives in the global QSS via objectName so theme switches
propagate without re-creating the widget."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton


class SegmentedControl(QFrame):
    changed = Signal(int, str)

    def __init__(self, items: list[str], parent=None):
        super().__init__(parent)
        self.setObjectName("SegContainer")
        self._items = items
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        self.buttons: list[QPushButton] = []
        for idx, label in enumerate(items):
            btn = QPushButton(label)
            btn.setObjectName("SegButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            if idx == 0:
                btn.setChecked(True)
            self._group.addButton(btn, idx)
            layout.addWidget(btn)
            self.buttons.append(btn)
        self._group.idClicked.connect(self._on_id_clicked)

    def _on_id_clicked(self, idx: int) -> None:
        self.changed.emit(idx, self._items[idx])

    def set_current(self, idx: int) -> None:
        btn = self._group.button(idx)
        if btn:
            btn.setChecked(True)

    def current_index(self) -> int:
        return self._group.checkedId()

    def set_item_text(self, idx: int, text: str) -> None:
        if 0 <= idx < len(self.buttons):
            self.buttons[idx].setText(text)
            self._items[idx] = text
