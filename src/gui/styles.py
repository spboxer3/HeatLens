"""Theme system — light (editorial paper) + dark (high-contrast IDE).

Both palettes share the same key names so `build_qss(palette)` can render
either theme without conditional branches. Switch at runtime via
`apply_theme(app, name)` to rebuild the application stylesheet on demand.
"""
from __future__ import annotations

from typing import Literal

ThemeName = Literal["light", "dark"]


PALETTE_LIGHT: dict[str, str] = {
    "bg":           "#F2EDDF",   # warm paper
    "bg_alt":       "#FFFFFF",   # input fields, viewer (pure white for clarity)
    "panel":        "#FBF8EE",
    "panel_alt":    "#FFFFFF",

    "border":       "#D6CDB8",
    "border_strong":"#A89E84",

    "text":         "#16110C",   # near black, ~16:1
    "text_muted":   "#473F35",   # WCAG AAA on bg
    "text_subtle":  "#7A6F5B",

    "accent":       "#C44512",   # deep heat orange — passes AA against white
    "accent_hover": "#A03808",
    "accent_press": "#7C2C04",
    "accent_soft":  "#FFE2CC",
    "on_accent":    "#FFFFFF",

    "success":      "#1F7F4F",
    "danger":       "#A32E1B",
    "warning":      "#8F5A05",

    # Component-specific anchors
    "viewer_bg":    "#EDE8DA",   # behind images in the viewer
    "code_text":    "#473F35",
}


PALETTE_DARK: dict[str, str] = {
    "bg":           "#15161D",   # blue-tinted near-black (not pure)
    "bg_alt":       "#23252F",   # input fields — clearly lighter than bg
    "panel":        "#1A1C24",
    "panel_alt":    "#262833",

    "border":       "#363846",
    "border_strong":"#535665",

    "text":         "#F5EFE1",   # warm near-white, ~14:1
    "text_muted":   "#C8BFA9",   # MUCH brighter than first attempt
    "text_subtle":  "#8D8474",

    "accent":       "#FF8A40",   # bright heat orange — pops on dark
    "accent_hover": "#FFA063",
    "accent_press": "#E0721F",
    "accent_soft":  "#3A2615",
    "on_accent":    "#15161D",   # dark text on bright orange → passes AA

    "success":      "#5DD9A0",
    "danger":       "#FF7560",
    "warning":      "#F4B040",

    "viewer_bg":    "#0E0F15",
    "code_text":    "#D8C9B0",
}


PALETTES: dict[str, dict[str, str]] = {
    "light": PALETTE_LIGHT,
    "dark":  PALETTE_DARK,
}


# Live palette reference used by code that needs PALETTE['...'] at runtime.
# Mutated by apply_theme() so existing call sites pick up the new values.
PALETTE: dict[str, str] = dict(PALETTE_LIGHT)


_FAMILY_DISPLAY = '"Space Grotesk", "Microsoft JhengHei", "Noto Sans TC", sans-serif'
_FAMILY_MONO    = '"JetBrains Mono", "Cascadia Code", "Consolas", monospace'


def build_qss(palette: dict[str, str]) -> str:
    p = palette
    return f"""
* {{
    font-family: {_FAMILY_DISPLAY};
    color: {p['text']};
}}

QMainWindow, QWidget#RootContainer {{
    background-color: {p['bg']};
}}

/* Side-panel containers / scroll areas inherit the main bg instead of
   Qt's default white. Only SectionCard / GlassCard show their own color. */
QScrollArea, QScrollArea > QWidget > QWidget {{
    background: transparent;
    border: none;
}}
QWidget#LeftInner, QWidget#RightPanel {{
    background: transparent;
}}

/* === Top bar / Status bar === */
QFrame#TopBar {{
    background-color: {p['panel_alt']};
    border-bottom: 1px solid {p['border']};
}}
QFrame#StatusBar {{
    background-color: {p['panel_alt']};
    border-top: 1px solid {p['border']};
}}

QLabel#BrandTitle {{
    font-size: 19px;
    font-weight: 700;
    letter-spacing: -0.2px;
    color: {p['text']};
}}
QLabel#BrandSubtitle {{
    color: {p['text_muted']};
    font-family: {_FAMILY_MONO};
    font-size: 10px;
    letter-spacing: 1.4px;
    text-transform: uppercase;
}}
QLabel#StatusText {{
    color: {p['text_muted']};
    font-family: {_FAMILY_MONO};
    font-size: 11px;
    letter-spacing: 0.3px;
}}

/* === Cards === */
QFrame.GlassCard {{
    background-color: {p['panel_alt']};
    border: 1px solid {p['border']};
    border-radius: 6px;
}}
QFrame.SectionCard {{
    background-color: {p['panel']};
    border: 1px solid {p['border']};
    border-radius: 6px;
}}

QLabel.SectionHeader {{
    font-family: {_FAMILY_MONO};
    font-size: 10px;
    font-weight: 600;
    color: {p['accent']};
    letter-spacing: 1.8px;
    text-transform: uppercase;
}}
QLabel.FieldLabel {{
    font-family: {_FAMILY_MONO};
    font-size: 10px;
    font-weight: 500;
    color: {p['text_muted']};
    letter-spacing: 0.5px;
    text-transform: uppercase;
}}
QLabel.MetaLine {{
    font-family: {_FAMILY_MONO};
    font-size: 10px;
    color: {p['text_subtle']};
    letter-spacing: 0.3px;
}}

/* === Inputs === */
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background-color: {p['bg_alt']};
    border: 1px solid {p['border']};
    border-radius: 4px;
    padding: 7px 10px;
    selection-background-color: {p['accent']};
    selection-color: {p['on_accent']};
    font-size: 13px;
    color: {p['text']};
}}
QLineEdit, QPlainTextEdit, QTextEdit {{
    font-family: {_FAMILY_MONO};
    font-size: 12px;
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QSpinBox:focus,
QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1px solid {p['accent']};
}}

QComboBox::drop-down {{ width: 22px; border: none; }}
QComboBox::down-arrow {{ image: none; }}
QComboBox QAbstractItemView {{
    background-color: {p['panel_alt']};
    color: {p['text']};
    border: 1px solid {p['border_strong']};
    selection-background-color: {p['accent_soft']};
    selection-color: {p['accent']};
    outline: none;
    padding: 4px;
}}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    width: 18px; border: none; background: transparent;
}}

/* === Buttons === */
QPushButton.PrimaryButton {{
    background-color: {p['accent']};
    color: {p['on_accent']};
    border: none;
    border-radius: 5px;
    padding: 10px 18px;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.3px;
}}
QPushButton.PrimaryButton:hover {{ background-color: {p['accent_hover']}; }}
QPushButton.PrimaryButton:pressed {{ background-color: {p['accent_press']}; }}
QPushButton.PrimaryButton:disabled {{
    background-color: {p['border_strong']};
    color: {p['on_accent']};
}}

QPushButton.SecondaryButton {{
    background-color: transparent;
    color: {p['text']};
    border: 1px solid {p['border_strong']};
    border-radius: 4px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton.SecondaryButton:hover {{
    border-color: {p['accent']};
    color: {p['accent']};
    background-color: {p['accent_soft']};
}}
QPushButton.SecondaryButton:pressed {{
    background-color: {p['accent']};
    color: {p['on_accent']};
    border-color: {p['accent']};
}}

QPushButton.GhostButton {{
    background: transparent;
    color: {p['text_muted']};
    border: none;
    padding: 5px 10px;
    font-size: 11px;
    font-family: {_FAMILY_MONO};
    letter-spacing: 0.4px;
}}
QPushButton.GhostButton:hover {{ color: {p['accent']}; }}

/* === Checkboxes === */
QCheckBox {{
    spacing: 8px;
    font-size: 12px;
    color: {p['text']};
}}
QCheckBox::indicator {{
    width: 16px; height: 16px;
    border: 1.4px solid {p['border_strong']};
    border-radius: 3px;
    background: {p['bg_alt']};
}}
QCheckBox::indicator:hover {{ border-color: {p['accent']}; }}
QCheckBox::indicator:checked {{
    background: {p['accent']};
    border-color: {p['accent']};
}}

/* === Progress === */
QProgressBar {{
    background: {p['border']};
    border: none;
    border-radius: 4px;
    height: 6px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    background: {p['accent']};
    border-radius: 4px;
}}

/* === Scrollbars === */
QScrollBar:vertical {{
    background: transparent; width: 10px; margin: 4px;
}}
QScrollBar::handle:vertical {{
    background: {p['border_strong']};
    border-radius: 3px;
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{ background: {p['accent']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QScrollBar:horizontal {{
    background: transparent; height: 10px; margin: 4px;
}}
QScrollBar::handle:horizontal {{
    background: {p['border_strong']}; border-radius: 3px; min-width: 28px;
}}
QScrollBar::handle:horizontal:hover {{ background: {p['accent']}; }}

/* === Image viewer area === */
QStackedWidget#ImageStack,
QGraphicsView#ImageViewer {{
    background: {p['viewer_bg']};
    border: 1px solid {p['border']};
    border-radius: 6px;
}}

/* === Run log === */
QPlainTextEdit#RunLog {{
    font-family: {_FAMILY_MONO};
    font-size: 11px;
    color: {p['code_text']};
    background-color: {p['bg_alt']};
    border: 1px solid {p['border']};
}}

/* === Misc === */
QFrame#Divider {{
    background: {p['border']};
    max-height: 1px;
    min-height: 1px;
    border: none;
}}

QToolTip {{
    background-color: {p['panel_alt']};
    color: {p['text']};
    border: 1px solid {p['border_strong']};
    border-radius: 4px;
    padding: 6px 10px;
    font-family: {_FAMILY_MONO};
    font-size: 11px;
}}

QPushButton#CollapseButton {{
    background: transparent;
    color: {p['text_subtle']};
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 0;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton#CollapseButton:hover {{
    background-color: {p['accent_soft']};
    color: {p['accent']};
    border-color: {p['accent_soft']};
}}
QPushButton#CollapseButton:pressed {{
    background-color: {p['accent']};
    color: {p['on_accent']};
}}

QPushButton#ThemeToggle {{
    background: transparent;
    color: {p['text_muted']};
    border: 1px solid {p['border']};
    border-radius: 4px;
    padding: 6px 10px;
    font-family: {_FAMILY_MONO};
    font-size: 11px;
    letter-spacing: 0.4px;
}}
QPushButton#ThemeToggle:hover {{
    border-color: {p['accent']};
    color: {p['accent']};
    background-color: {p['accent_soft']};
}}

/* === Segmented control (now driven by global QSS, no widget-local style) === */
QFrame#SegContainer {{
    background-color: {p['bg_alt']};
    border: 1px solid {p['border']};
    border-radius: 5px;
    padding: 3px;
}}
QPushButton#SegButton {{
    background: transparent;
    color: {p['text_muted']};
    border: none;
    border-radius: 3px;
    padding: 6px 14px;
    font-family: {_FAMILY_MONO};
    font-size: 11px;
    font-weight: 500;
    letter-spacing: 0.6px;
    text-transform: uppercase;
}}
QPushButton#SegButton:hover {{ color: {p['text']}; }}
QPushButton#SegButton:checked {{
    background-color: {p['accent']};
    color: {p['on_accent']};
    font-weight: 600;
}}

QMessageBox {{
    background-color: {p['panel_alt']};
}}
QMessageBox QLabel {{
    color: {p['text']};
    font-size: 13px;
}}
"""


def apply_theme(app, name: ThemeName) -> dict[str, str]:
    """Update the live PALETTE dict and reapply the application stylesheet.

    Returns the active palette dict so callers can drive theme-aware
    secondary updates if needed."""
    chosen = PALETTES.get(name, PALETTE_LIGHT)
    PALETTE.clear()
    PALETTE.update(chosen)
    app.setStyleSheet(build_qss(chosen))
    return chosen


# Backward-compat: code that does `from .styles import APP_STYLESHEET`
APP_STYLESHEET = build_qss(PALETTE_LIGHT)
