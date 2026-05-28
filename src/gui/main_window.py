"""Main window for HeatLens."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QGuiApplication, QIcon, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..config import (
    ENV_FILE,
    ICON_PATH,
    ICON_PNG_PATH,
    AppConfig,
    PROVIDER_BASE_URL_ENV,
    PROVIDER_DEFAULT_MODELS,
    PROVIDER_ENV_KEYS,
    load_api_key,
    load_base_url,
    update_env_file,
)
from ..i18n import (
    available_locales,
    current_locale,
    locale_display_name,
    set_locale,
    t,
)
from ..workers.pipeline import AnalyzerWorker
from .styles import PALETTE
from .widgets.image_viewer import ImageViewer
from .widgets.inputs import NoWheelComboBox, NoWheelDoubleSpinBox, NoWheelSpinBox
from .widgets.section_card import SectionCard
from .widgets.segmented import SegmentedControl


def _drop_shadow(widget: QWidget, blur: int = 24, y: int = 4, alpha: int = 28) -> None:
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, y)
    eff.setColor(Qt.GlobalColor.black)
    color = eff.color()
    color.setAlpha(alpha)
    eff.setColor(color)
    widget.setGraphicsEffect(eff)


def _make_logo_icon(size: int = 28) -> QPixmap:
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    grad_color_a = Qt.GlobalColor.darkMagenta
    painter.setBrush(grad_color_a)
    painter.drawRoundedRect(0, 0, size, size, size * 0.32, size * 0.32)
    painter.setBrush(Qt.white)
    inset = size * 0.30
    painter.drawEllipse(
        int(size / 2 - inset / 2),
        int(size / 2 - inset / 2),
        int(inset),
        int(inset),
    )
    painter.setBrush(grad_color_a)
    painter.drawEllipse(
        int(size / 2 - inset / 4),
        int(size / 2 - inset / 4),
        int(inset / 2),
        int(inset / 2),
    )
    painter.end()
    return pix


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HeatLens")
        self.setMinimumSize(1280, 820)
        self.resize(1480, 920)
        if ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(ICON_PATH)))
        else:
            self.setWindowIcon(QIcon(_make_logo_icon(64)))

        self.config = AppConfig()
        self._worker: Optional[AnalyzerWorker] = None
        self._latest_screenshot: Optional[Path] = None
        self._latest_heatmap: Optional[Path] = None
        self._latest_overlay: Optional[Path] = None
        self._latest_ai_text: str = ""

        self._settings = QSettings("Roland Chien", "HeatLens")
        self._theme: str = self._settings.value("theme", "light", type=str) or "light"
        if self._theme not in ("light", "dark"):
            self._theme = "light"

        # i18n: locale before any widget creation so initial text is correct
        saved_locale = self._settings.value("locale", "zh_TW", type=str) or "zh_TW"
        if saved_locale not in available_locales():
            saved_locale = "zh_TW"
        set_locale(saved_locale)
        self._locale: str = saved_locale

        # Registry of (widget, applier) tuples for live re-translation
        self._translatable: list[tuple[object, object]] = []

        root = QWidget()
        root.setObjectName("RootContainer")
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_top_bar())
        root_layout.addWidget(self._build_body(), stretch=1)
        root_layout.addWidget(self._build_status_bar())

        QShortcut(QKeySequence("Ctrl+1"), self, activated=self._toggle_left_panel)
        QShortcut(QKeySequence("Ctrl+2"), self, activated=self._toggle_right_panel)
        QShortcut(QKeySequence("Ctrl+T"), self, activated=self._toggle_theme)
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self._toggle_locale)

        # Apply persisted theme on first show.
        from .styles import apply_theme as _apply_theme
        app = QGuiApplication.instance()
        if app is not None:
            _apply_theme(app, self._theme)

        self._sync_provider_defaults()

    # ----------------------------- i18n helpers -----------------------------
    def _tr_register(self, widget, applier) -> None:
        """Apply translation now and remember it for live re-translation."""
        self._translatable.append((widget, applier))
        applier(widget)

    def _tr_text(self, widget, key: str) -> None:
        self._tr_register(widget, lambda w, k=key: w.setText(t(k)))

    def _tr_placeholder(self, widget, key: str) -> None:
        self._tr_register(widget, lambda w, k=key: w.setPlaceholderText(t(k)))

    def _tr_tooltip(self, widget, key: str) -> None:
        self._tr_register(widget, lambda w, k=key: w.setToolTip(t(k)))

    def _tr_section(self, card, key: str) -> None:
        self._tr_register(card, lambda w, k=key: w.set_title(t(k)))

    def _tr_seg_item(self, seg, idx: int, key: str) -> None:
        self._tr_register(seg, lambda w, k=key, i=idx: w.set_item_text(i, t(k)))

    def _retranslate_all(self) -> None:
        for widget, applier in list(self._translatable):
            try:
                applier(widget)
            except RuntimeError:
                pass  # widget destroyed
        # buttons whose text depends on state — re-derive
        if hasattr(self, "theme_btn"):
            self.theme_btn.setText(self._theme_button_label())
        if hasattr(self, "lang_btn"):
            self.lang_btn.setText(self._lang_button_label())

    def _make_crisp_logo(self, size: int) -> QPixmap:
        """Load logo from the 256×256 PNG and downscale to (size × DPR) so it
        stays crisp at any Windows display-scaling (125 / 150 / 175 / 200%)."""
        dpr = self.devicePixelRatioF() or 1.0
        physical = max(1, int(round(size * dpr)))
        src = None
        if ICON_PNG_PATH.exists():
            src = QPixmap(str(ICON_PNG_PATH))
        elif ICON_PATH.exists():
            src = QPixmap(str(ICON_PATH))
        if src is None or src.isNull():
            return _make_logo_icon(size)
        scaled = src.scaled(
            physical, physical, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        scaled.setDevicePixelRatio(dpr)
        return scaled

    # ----------------------------- Top bar -----------------------------
    def _build_top_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(64)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(24, 10, 24, 10)
        layout.setSpacing(14)

        logo = QLabel()
        logo.setPixmap(self._make_crisp_logo(34))
        logo.setFixedSize(34, 34)
        logo.setAlignment(Qt.AlignCenter)
        layout.addWidget(logo)

        title_box = QVBoxLayout()
        title_box.setContentsMargins(0, 0, 0, 0)
        title_box.setSpacing(0)
        title = QLabel("HeatLens")
        title.setObjectName("BrandTitle")
        subtitle = QLabel()
        subtitle.setObjectName("BrandSubtitle")
        self._tr_text(subtitle, "topbar.subtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        layout.addLayout(title_box)
        layout.addStretch(1)

        self.lang_btn = QPushButton(self._lang_button_label())
        self.lang_btn.setObjectName("ThemeToggle")
        self.lang_btn.setCursor(Qt.PointingHandCursor)
        self._tr_tooltip(self.lang_btn, "tooltip.lang")
        self.lang_btn.clicked.connect(self._toggle_locale)
        layout.addWidget(self.lang_btn)

        self.theme_btn = QPushButton(self._theme_button_label())
        self.theme_btn.setObjectName("ThemeToggle")
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        self._tr_tooltip(self.theme_btn, "tooltip.theme")
        self.theme_btn.clicked.connect(self._toggle_theme)
        layout.addWidget(self.theme_btn)

        self.run_button = QPushButton()
        self.run_button.setProperty("class", "PrimaryButton")
        self.run_button.setObjectName("RunBtn")
        self.run_button.setCursor(Qt.PointingHandCursor)
        self.run_button.setFixedHeight(40)
        self.run_button.setMinimumWidth(160)
        self.run_button.clicked.connect(self._start_pipeline)
        self._tr_text(self.run_button, "btn.run")
        layout.addWidget(self.run_button)

        self.rerun_ai_button = QPushButton()
        self.rerun_ai_button.setProperty("class", "SecondaryButton")
        self.rerun_ai_button.setCursor(Qt.PointingHandCursor)
        self.rerun_ai_button.setEnabled(False)
        self.rerun_ai_button.clicked.connect(self._rerun_ai_only)
        self._tr_text(self.rerun_ai_button, "btn.rerun_ai")
        layout.addWidget(self.rerun_ai_button)

        self.open_output_button = QPushButton()
        self.open_output_button.setProperty("class", "GhostButton")
        self.open_output_button.setCursor(Qt.PointingHandCursor)
        self.open_output_button.clicked.connect(self._open_output_dir)
        self._tr_text(self.open_output_button, "btn.open_output")
        layout.addWidget(self.open_output_button)

        return bar

    # ----------------------------- Status bar -----------------------------
    def _build_status_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("StatusBar")
        bar.setFixedHeight(36)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(20, 6, 20, 6)
        layout.setSpacing(12)

        self.status_label = QLabel()
        self.status_label.setObjectName("StatusText")
        self._tr_text(self.status_label, "status.ready")
        layout.addWidget(self.status_label)

        layout.addStretch(1)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(200)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        layout.addWidget(self.progress_bar)
        return bar

    # ----------------------------- Body -----------------------------
    def _build_body(self) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(8)

        self.left_panel = self._build_left_column()
        self.center_panel = self._build_center_column()
        self.right_panel = self._build_right_column()
        self.toggle_left_btn = self._make_collapse_btn("left")
        self.toggle_right_btn = self._make_collapse_btn("right")

        layout.addWidget(self.left_panel, stretch=0)
        layout.addWidget(self.toggle_left_btn, stretch=0)
        layout.addWidget(self.center_panel, stretch=1)
        layout.addWidget(self.toggle_right_btn, stretch=0)
        layout.addWidget(self.right_panel, stretch=0)
        return container

    def _make_collapse_btn(self, side: str) -> QPushButton:
        btn = QPushButton("◀" if side == "left" else "▶")
        btn.setObjectName("CollapseButton")
        btn.setFixedWidth(22)
        btn.setMinimumHeight(64)
        btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        btn.setCursor(Qt.PointingHandCursor)
        self._tr_tooltip(btn, "tooltip.collapse")
        if side == "left":
            btn.clicked.connect(self._toggle_left_panel)
        else:
            btn.clicked.connect(self._toggle_right_panel)
        return btn

    def _toggle_left_panel(self) -> None:
        visible = self.left_panel.isVisible()
        self.left_panel.setVisible(not visible)
        self.toggle_left_btn.setText("▶" if visible else "◀")

    def _toggle_right_panel(self) -> None:
        visible = self.right_panel.isVisible()
        self.right_panel.setVisible(not visible)
        self.toggle_right_btn.setText("◀" if visible else "▶")

    def _theme_button_label(self) -> str:
        return t("btn.theme_to_dark") if self._theme == "light" else t("btn.theme_to_light")

    def _lang_button_label(self) -> str:
        # Show the OTHER language as the button label (action it will take)
        return t("btn.lang_label_en") if self._locale == "zh_TW" else t("btn.lang_label_zh")

    def _toggle_theme(self) -> None:
        from .styles import apply_theme as _apply_theme
        self._theme = "dark" if self._theme == "light" else "light"
        self._settings.setValue("theme", self._theme)
        app = QGuiApplication.instance()
        if app is not None:
            _apply_theme(app, self._theme)
        if hasattr(self, "theme_btn"):
            self.theme_btn.setText(self._theme_button_label())
        self.status_label.setText(t("status.theme_saved", theme=self._theme))

    def _toggle_locale(self) -> None:
        self._locale = "en" if self._locale == "zh_TW" else "zh_TW"
        set_locale(self._locale)
        self._settings.setValue("locale", self._locale)
        self._retranslate_all()
        self.status_label.setText(
            t("status.lang_saved", lang=locale_display_name(self._locale))
        )

    # ----- LEFT column: controls -----
    def _build_left_column(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setFixedWidth(400)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)

        inner = QWidget()
        inner.setObjectName("LeftInner")
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(2, 2, 6, 2)
        layout.setSpacing(14)

        layout.addWidget(self._section_capture())
        layout.addWidget(self._section_saliency())
        layout.addWidget(self._section_ai())
        layout.addStretch(1)

        scroll.setWidget(inner)
        return scroll

    def _section_capture(self) -> QWidget:
        card = SectionCard(t("section.capture"))
        self._tr_section(card, "section.capture")
        _drop_shadow(card, blur=20, y=2, alpha=18)
        body = card.content_layout()

        body.addWidget(self._tr_field_label("field.url"))
        self.url_input = QLineEdit()
        self._tr_placeholder(self.url_input, "placeholder.url")
        body.addWidget(self.url_input)

        body.addWidget(self._tr_field_label("field.viewport_w"))
        self.viewport_w = NoWheelSpinBox()
        self.viewport_w.setRange(320, 3840)
        self.viewport_w.setSingleStep(20)
        self.viewport_w.setValue(self.config.capture.viewport_width)
        body.addWidget(self.viewport_w)

        body.addWidget(self._tr_field_label("field.viewport_h"))
        self.viewport_h = NoWheelSpinBox()
        self.viewport_h.setRange(320, 2400)
        self.viewport_h.setSingleStep(20)
        self.viewport_h.setValue(self.config.capture.viewport_height)
        body.addWidget(self.viewport_h)

        body.addWidget(self._tr_field_label("field.wait_until"))
        self.wait_until = NoWheelComboBox()
        self.wait_until.addItems(["networkidle", "load", "domcontentloaded"])
        self.wait_until.setCurrentText(self.config.capture.wait_until)
        body.addWidget(self.wait_until)

        body.addWidget(self._tr_field_label("field.nav_timeout"))
        self.nav_timeout = NoWheelSpinBox()
        self.nav_timeout.setRange(5, 300)
        self.nav_timeout.setValue(self.config.capture.nav_timeout_ms // 1000)
        body.addWidget(self.nav_timeout)

        body.addWidget(self._tr_field_label("field.shot_timeout"))
        self.shot_timeout = NoWheelSpinBox()
        self.shot_timeout.setRange(5, 300)
        self.shot_timeout.setValue(self.config.capture.screenshot_timeout_ms // 1000)
        body.addWidget(self.shot_timeout)

        self.full_page_check = QCheckBox()
        self._tr_text(self.full_page_check, "check.full_page")
        self.full_page_check.setChecked(self.config.capture.full_page)
        body.addWidget(self.full_page_check)

        self.scroll_check = QCheckBox()
        self._tr_text(self.scroll_check, "check.scroll_lazy")
        self.scroll_check.setChecked(self.config.capture.scroll_to_bottom)
        body.addWidget(self.scroll_check)

        self.headless_check = QCheckBox()
        self._tr_text(self.headless_check, "check.headless")
        self.headless_check.setChecked(self.config.capture.headless)
        body.addWidget(self.headless_check)

        body.addWidget(self._tr_field_label("field.user_agent"))
        self.user_agent = QLineEdit()
        self._tr_placeholder(self.user_agent, "placeholder.ua")
        body.addWidget(self.user_agent)

        # Custom CSS injection — collapsed by default, expand when checkbox is on
        self.custom_css_check = QCheckBox()
        self._tr_text(self.custom_css_check, "check.custom_css")
        self.custom_css_check.setChecked(False)
        body.addWidget(self.custom_css_check)

        self.custom_css_input = QPlainTextEdit()
        self.custom_css_input.setFixedHeight(90)
        self._tr_placeholder(self.custom_css_input, "placeholder.custom_css")
        self.custom_css_input.setVisible(False)
        body.addWidget(self.custom_css_input)
        self.custom_css_check.toggled.connect(self.custom_css_input.setVisible)

        return card

    def _section_saliency(self) -> QWidget:
        card = SectionCard(t("section.saliency"))
        self._tr_section(card, "section.saliency")
        _drop_shadow(card, blur=20, y=2, alpha=18)
        body = card.content_layout()

        body.addWidget(self._tr_field_label("field.max_side"))
        self.max_side = NoWheelSpinBox()
        self.max_side.setRange(384, 4096)
        self.max_side.setSingleStep(64)
        self.max_side.setValue(self.config.saliency.max_side)
        body.addWidget(self.max_side)

        body.addWidget(self._tr_field_label("field.alpha"))
        self.alpha_spin = NoWheelDoubleSpinBox()
        self.alpha_spin.setRange(0.0, 1.0)
        self.alpha_spin.setSingleStep(0.05)
        self.alpha_spin.setDecimals(2)
        self.alpha_spin.setValue(self.config.saliency.overlay_alpha)
        body.addWidget(self.alpha_spin)

        body.addWidget(self._tr_field_label("field.device"))
        self.device_combo = NoWheelComboBox()
        self.device_combo.addItems(["auto", "cuda", "cpu"])
        self.device_combo.setCurrentText(self.config.saliency.device)
        body.addWidget(self.device_combo)

        body.addWidget(self._tr_field_label("field.colormap"))
        self.cmap_combo = NoWheelComboBox()
        self.cmap_combo.addItems(["jet", "inferno", "viridis", "magma", "hot", "turbo"])
        self.cmap_combo.setCurrentText(self.config.saliency.colormap)
        body.addWidget(self.cmap_combo)

        hint = QLabel()
        hint.setWordWrap(True)
        hint.setProperty("class", "MetaLine")
        self._tr_text(hint, "hint.saliency")
        body.addWidget(hint)

        return card

    def _section_ai(self) -> QWidget:
        card = SectionCard(t("section.ai"))
        self._tr_section(card, "section.ai")
        _drop_shadow(card, blur=20, y=2, alpha=18)
        body = card.content_layout()

        self.enable_ai_check = QCheckBox()
        self._tr_text(self.enable_ai_check, "check.enable_ai")
        self.enable_ai_check.setChecked(False)
        body.addWidget(self.enable_ai_check)

        body.addWidget(self._tr_field_label("field.provider"))
        self.provider_combo = NoWheelComboBox()
        self.provider_combo.addItems(["openai", "gemini", "claude"])
        self.provider_combo.setCurrentText(self.config.ai.provider)
        self.provider_combo.currentTextChanged.connect(self._sync_provider_defaults)
        body.addWidget(self.provider_combo)

        body.addWidget(self._tr_field_label("field.model"))
        self.model_input = QLineEdit()
        body.addWidget(self.model_input)

        body.addWidget(self._tr_field_label("field.api_key"))
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self._tr_placeholder(self.api_key_input, "placeholder.api_key")
        body.addWidget(self.api_key_input)

        body.addWidget(self._tr_field_label("field.base_url"))
        self.base_url_input = QLineEdit()
        self._tr_placeholder(self.base_url_input, "placeholder.base_url")
        body.addWidget(self.base_url_input)

        save_env_row = QHBoxLayout()
        save_env_row.setSpacing(8)
        self.save_env_btn = QPushButton()
        self.save_env_btn.setProperty("class", "SecondaryButton")
        self.save_env_btn.setCursor(Qt.PointingHandCursor)
        self._tr_text(self.save_env_btn, "btn.save_env")
        self._tr_tooltip(self.save_env_btn, "tooltip.save_env")
        self.save_env_btn.clicked.connect(self._save_provider_to_env)
        save_env_row.addWidget(self.save_env_btn)
        save_env_row.addStretch(1)
        body.addLayout(save_env_row)

        body.addWidget(self._tr_field_label("field.temperature"))
        self.temp_spin = NoWheelDoubleSpinBox()
        self.temp_spin.setRange(0.0, 1.5)
        self.temp_spin.setSingleStep(0.05)
        self.temp_spin.setDecimals(2)
        self.temp_spin.setValue(self.config.ai.temperature)
        body.addWidget(self.temp_spin)

        body.addWidget(self._tr_field_label("field.max_tokens"))
        self.max_tok = NoWheelSpinBox()
        self.max_tok.setRange(256, 32000)
        self.max_tok.setSingleStep(128)
        self.max_tok.setValue(self.config.ai.max_tokens)
        body.addWidget(self.max_tok)

        body.addWidget(self._tr_field_label("field.ai_timeout"))
        self.ai_timeout = NoWheelSpinBox()
        self.ai_timeout.setRange(15, 600)
        self.ai_timeout.setValue(self.config.ai.timeout_s)
        body.addWidget(self.ai_timeout)

        body.addWidget(self._tr_field_label("field.extra_context"))
        self.extra_context = QPlainTextEdit()
        self.extra_context.setFixedHeight(80)
        self._tr_placeholder(self.extra_context, "placeholder.extra_context")
        body.addWidget(self.extra_context)

        return card

    # ----- CENTER column: image viewer -----
    def _build_center_column(self) -> QWidget:
        wrapper = QFrame()
        wrapper.setProperty("class", "GlassCard")
        wrapper.setAttribute(Qt.WA_StyledBackground, True)
        _drop_shadow(wrapper, blur=28, y=4, alpha=22)
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        view_title = QLabel()
        view_title.setProperty("class", "SectionHeader")
        self._tr_register(view_title, lambda w: w.setText(t("section.view").upper()))
        top_row.addWidget(view_title)
        top_row.addStretch(1)

        self.view_switch = SegmentedControl([t("seg.original"), t("seg.heatmap"), t("seg.overlay")])
        self._tr_seg_item(self.view_switch, 0, "seg.original")
        self._tr_seg_item(self.view_switch, 1, "seg.heatmap")
        self._tr_seg_item(self.view_switch, 2, "seg.overlay")
        self.view_switch.changed.connect(lambda idx, _label: self.image_stack.setCurrentIndex(idx))
        top_row.addWidget(self.view_switch)

        self.fit_btn = QPushButton()
        self.fit_btn.setProperty("class", "SecondaryButton")
        self.fit_btn.setCursor(Qt.PointingHandCursor)
        self.fit_btn.clicked.connect(self._fit_current)
        self._tr_text(self.fit_btn, "btn.fit")
        top_row.addSpacing(8)
        top_row.addWidget(self.fit_btn)

        self.zoom100_btn = QPushButton()
        self.zoom100_btn.setProperty("class", "SecondaryButton")
        self.zoom100_btn.setCursor(Qt.PointingHandCursor)
        self.zoom100_btn.clicked.connect(self._zoom100_current)
        self._tr_text(self.zoom100_btn, "btn.zoom_100")
        top_row.addWidget(self.zoom100_btn)

        layout.addLayout(top_row)

        self.image_stack = QStackedWidget()
        self.image_stack.setObjectName("ImageStack")
        self.viewer_original = ImageViewer()
        self.viewer_heatmap = ImageViewer()
        self.viewer_overlay = ImageViewer()
        for v in (self.viewer_original, self.viewer_heatmap, self.viewer_overlay):
            v.setObjectName("ImageViewer")
            self.image_stack.addWidget(v)
        layout.addWidget(self.image_stack, stretch=1)

        self.image_meta = QLabel()
        self.image_meta.setProperty("class", "MetaLine")
        self.image_meta.setWordWrap(True)
        self._tr_text(self.image_meta, "viewer.empty")
        layout.addWidget(self.image_meta)

        return wrapper

    # ----- RIGHT column: AI output + log -----
    def _build_right_column(self) -> QWidget:
        wrapper = QWidget()
        wrapper.setObjectName("RightPanel")
        wrapper.setFixedWidth(400)
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        ai_card = SectionCard(t("section.ai_analysis"))
        self._tr_section(ai_card, "section.ai_analysis")
        _drop_shadow(ai_card, blur=24, y=3, alpha=20)
        ai_body = ai_card.content_layout()

        self.ai_meta = QLabel()
        self.ai_meta.setProperty("class", "MetaLine")
        self._tr_text(self.ai_meta, "ai.empty_meta")
        ai_body.addWidget(self.ai_meta)

        self.ai_output = QTextEdit()
        self.ai_output.setReadOnly(True)
        self._tr_placeholder(self.ai_output, "ai.placeholder")
        self.ai_output.setMinimumHeight(360)
        ai_body.addWidget(self.ai_output, stretch=1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.copy_btn = QPushButton()
        self.copy_btn.setProperty("class", "SecondaryButton")
        self.copy_btn.setCursor(Qt.PointingHandCursor)
        self.copy_btn.clicked.connect(self._copy_ai_text)
        self._tr_text(self.copy_btn, "btn.copy")
        btn_row.addWidget(self.copy_btn)

        self.save_btn = QPushButton()
        self.save_btn.setProperty("class", "SecondaryButton")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.clicked.connect(self._save_ai_text)
        self._tr_text(self.save_btn, "btn.export_md")
        btn_row.addWidget(self.save_btn)
        btn_row.addStretch(1)
        ai_body.addLayout(btn_row)
        layout.addWidget(ai_card, stretch=1)

        log_card = SectionCard(t("section.run_log"))
        self._tr_section(log_card, "section.run_log")
        _drop_shadow(log_card, blur=24, y=3, alpha=20)
        log_body = log_card.content_layout()
        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("RunLog")
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(140)
        log_body.addWidget(self.log_view)
        layout.addWidget(log_card)

        return wrapper

    # ----------------------------- Helpers -----------------------------
    def _tr_field_label(self, key: str) -> QLabel:
        lbl = QLabel()
        lbl.setProperty("class", "FieldLabel")
        self._tr_text(lbl, key)
        return lbl

    def _sync_provider_defaults(self, *_args) -> None:
        provider = self.provider_combo.currentText()
        default_model = PROVIDER_DEFAULT_MODELS.get(provider, "")
        # only auto-fill when empty or matches a stale default
        if not self.model_input.text() or self.model_input.text() in PROVIDER_DEFAULT_MODELS.values():
            self.model_input.setText(default_model)
        env_key = load_api_key(provider)
        if env_key and not self.api_key_input.text():
            self.api_key_input.setText(env_key)
        env_base = load_base_url(provider)
        if env_base and not self.base_url_input.text():
            self.base_url_input.setText(env_base)

    def _collect_config(self) -> AppConfig:
        cfg = AppConfig()
        cfg.capture.url = self.url_input.text().strip()
        cfg.capture.viewport_width = self.viewport_w.value()
        cfg.capture.viewport_height = self.viewport_h.value()
        cfg.capture.wait_until = self.wait_until.currentText()
        cfg.capture.nav_timeout_ms = self.nav_timeout.value() * 1000
        cfg.capture.screenshot_timeout_ms = self.shot_timeout.value() * 1000
        cfg.capture.full_page = self.full_page_check.isChecked()
        cfg.capture.scroll_to_bottom = self.scroll_check.isChecked()
        cfg.capture.headless = self.headless_check.isChecked()
        cfg.capture.user_agent = self.user_agent.text().strip()
        cfg.capture.custom_css = (
            self.custom_css_input.toPlainText()
            if self.custom_css_check.isChecked()
            else ""
        )

        cfg.saliency.max_side = self.max_side.value()
        cfg.saliency.overlay_alpha = float(self.alpha_spin.value())
        cfg.saliency.device = self.device_combo.currentText()
        cfg.saliency.colormap = self.cmap_combo.currentText()

        cfg.ai.provider = self.provider_combo.currentText()
        cfg.ai.model = self.model_input.text().strip()
        cfg.ai.api_key = self.api_key_input.text().strip() or load_api_key(cfg.ai.provider)
        cfg.ai.base_url = self.base_url_input.text().strip() or load_base_url(cfg.ai.provider)
        cfg.ai.temperature = float(self.temp_spin.value())
        cfg.ai.max_tokens = self.max_tok.value()
        cfg.ai.timeout_s = self.ai_timeout.value()
        return cfg

    # ----------------------------- Actions -----------------------------
    def _start_pipeline(self) -> None:
        cfg = self._collect_config()
        if not cfg.capture.url:
            QMessageBox.warning(self, t("dlg.missing_url_title"), t("dlg.missing_url_body"))
            return
        enable_ai = self.enable_ai_check.isChecked()
        if enable_ai and not cfg.ai.api_key:
            QMessageBox.warning(
                self,
                t("dlg.missing_key_title"),
                t("dlg.missing_key_body", provider=cfg.ai.provider.upper()),
            )
            return
        self.config = cfg
        self._launch_worker(
            cfg, run_capture=True, run_saliency=True, run_ai=enable_ai
        )

    def _rerun_ai_only(self) -> None:
        if not self._latest_screenshot or not self._latest_overlay:
            QMessageBox.information(
                self, t("dlg.no_heatmap_title"), t("dlg.no_heatmap_body")
            )
            return
        cfg = self._collect_config()
        if not cfg.ai.api_key:
            QMessageBox.warning(
                self,
                t("dlg.missing_key_title"),
                t("dlg.missing_key_body", provider=cfg.ai.provider.upper()),
            )
            return
        if not self.enable_ai_check.isChecked():
            self.enable_ai_check.setChecked(True)
        self.config = cfg
        self._launch_worker(
            cfg,
            run_capture=False,
            run_saliency=False,
            run_ai=True,
            screenshot=self._latest_screenshot,
            overlay=self._latest_overlay,
        )

    def _launch_worker(
        self,
        cfg: AppConfig,
        run_capture: bool,
        run_saliency: bool,
        run_ai: bool,
        screenshot: Optional[Path] = None,
        overlay: Optional[Path] = None,
    ) -> None:
        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, t("dlg.running_title"), t("dlg.running_body"))
            return
        self.run_button.setEnabled(False)
        self.rerun_ai_button.setEnabled(False)
        self.progress_bar.setRange(0, 0)  # indeterminate
        self.status_label.setText(t("status.starting"))
        self.log_view.clear()
        if run_ai:
            self.ai_output.clear()
            self.ai_meta.setText(
                t("ai.calling_meta", provider=cfg.ai.provider, model=cfg.ai.model)
            )

        worker = AnalyzerWorker(
            cfg,
            run_capture=run_capture,
            run_saliency=run_saliency,
            run_ai=run_ai,
            existing_screenshot=screenshot,
            existing_overlay=overlay,
            extra_context=self.extra_context.toPlainText(),
            parent=self,
        )
        worker.progress.connect(self._on_progress)
        worker.log_line.connect(self._on_log)
        worker.stage_capture.connect(self._on_capture_done)
        worker.stage_saliency.connect(self._on_saliency_done)
        worker.stage_ai.connect(self._on_ai_done)
        worker.finished_ok.connect(self._on_finished_ok)
        worker.failed.connect(self._on_failed)
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        worker.start()

    # ----------------------------- Worker callbacks -----------------------------
    def _on_progress(self, message: str, percent: int) -> None:
        self.status_label.setText(message)
        if percent < 0:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(percent)

    def _on_log(self, line: str) -> None:
        self.log_view.appendPlainText(line)

    def _on_capture_done(self, payload: dict) -> None:
        path = Path(payload["image_path"])
        self._latest_screenshot = path
        self.viewer_original.show_image(path)
        meta = t(
            "image.meta_line",
            title=payload.get("page_title") or "(untitled)",
            url=payload.get("final_url", ""),
            w=payload["viewport"][0],
            h=payload["viewport"][1],
            dur=payload["duration_s"],
        )
        self.image_meta.setText(meta)
        self.view_switch.set_current(0)
        self.image_stack.setCurrentIndex(0)

    def _on_saliency_done(self, payload: dict) -> None:
        heatmap = Path(payload["heatmap_path"])
        overlay = Path(payload["overlay_path"])
        self._latest_heatmap = heatmap
        self._latest_overlay = overlay
        self.viewer_heatmap.show_image(heatmap)
        self.viewer_overlay.show_image(overlay)
        self.view_switch.set_current(2)
        self.image_stack.setCurrentIndex(2)
        self.rerun_ai_button.setEnabled(True)

    def _on_ai_done(self, payload: dict) -> None:
        text = payload.get("text", "")
        self._latest_ai_text = text
        self.ai_output.setMarkdown(text)
        meta = t(
            "ai.done_meta",
            provider=payload.get("provider", ""),
            model=payload.get("model", ""),
            chars=len(text),
        )
        if payload.get("truncated"):
            meta += t("ai.truncated", reason=payload.get("finish_reason"))
            self.ai_meta.setStyleSheet(f"color: {PALETTE['danger']};")
        else:
            self.ai_meta.setStyleSheet("")
        self.ai_meta.setText(meta)

    def _on_finished_ok(self, payload: dict) -> None:
        self.status_label.setText(t("progress.done"))
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)

    def _on_failed(self, message: str) -> None:
        self.status_label.setText(t("progress.failed"))
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        QMessageBox.critical(self, t("dlg.failed_title"), message)

    def _on_worker_finished(self) -> None:
        self.run_button.setEnabled(True)
        self.rerun_ai_button.setEnabled(
            self._latest_screenshot is not None and self._latest_overlay is not None
        )

    # ----------------------------- Toolbar actions -----------------------------
    def _fit_current(self) -> None:
        idx = self.image_stack.currentIndex()
        widget = self.image_stack.widget(idx)
        if isinstance(widget, ImageViewer):
            widget.fit_to_window()

    def _zoom100_current(self) -> None:
        idx = self.image_stack.currentIndex()
        widget = self.image_stack.widget(idx)
        if isinstance(widget, ImageViewer):
            widget.reset_zoom_100()

    def _copy_ai_text(self) -> None:
        # 用原始 markdown(setMarkdown 渲染後 toPlainText 會吃掉 # / ** 標記)
        text = self._latest_ai_text or self.ai_output.toPlainText()
        if not text:
            return
        QGuiApplication.clipboard().setText(text)
        self.status_label.setText(t("status.copied"))

    def _save_ai_text(self) -> None:
        text = self._latest_ai_text or self.ai_output.toPlainText()
        if not text:
            QMessageBox.information(
                self, t("dlg.no_content_title"), t("dlg.no_content_body")
            )
            return
        path, _ = QFileDialog.getSaveFileName(
            self, t("dlg.export_md_caption"), "ui_analysis.md",
            "Markdown (*.md);;All files (*)"
        )
        if not path:
            return
        Path(path).write_text(text, encoding="utf-8")
        self.status_label.setText(t("status.saved_path", path=path))

    def _open_output_dir(self) -> None:
        from ..config import OUTPUT_DIR
        import os
        if os.name == "nt":
            os.startfile(str(OUTPUT_DIR))  # noqa: S606 — Windows shell open
        else:
            import subprocess
            subprocess.Popen(["xdg-open", str(OUTPUT_DIR)])

    def _save_provider_to_env(self) -> None:
        provider = self.provider_combo.currentText()
        api_key = self.api_key_input.text().strip()
        model = self.model_input.text().strip()
        base_url = self.base_url_input.text().strip()

        api_key_env = PROVIDER_ENV_KEYS.get(provider)
        base_url_env = PROVIDER_BASE_URL_ENV.get(provider)
        model_env_map = {
            "openai": "OPENAI_MODEL",
            "gemini": "GEMINI_MODEL",
            "claude": "ANTHROPIC_MODEL",
        }
        model_env = model_env_map.get(provider)

        if not api_key_env:
            QMessageBox.warning(
                self,
                t("dlg.unknown_provider", provider=provider),
                t("dlg.unknown_provider", provider=provider),
            )
            return
        if not api_key and not model and not base_url:
            QMessageBox.warning(
                self,
                t("dlg.nothing_to_save_title"),
                t("dlg.nothing_to_save_body"),
            )
            return

        updates: dict[str, str] = {}
        if api_key:
            updates[api_key_env] = api_key
        if model and model_env:
            updates[model_env] = model
        # Base URL: empty 也允許寫入(代表清除原本值)
        if base_url_env:
            updates[base_url_env] = base_url

        try:
            target = update_env_file(updates)
        except OSError as exc:
            QMessageBox.critical(
                self,
                t("dlg.save_failed_title"),
                t("dlg.save_failed_body", err=str(exc)),
            )
            return

        saved_keys = ", ".join(updates.keys())
        self.status_label.setText(
            t("status.saved_env", count=len(updates), file=target.name)
        )
        QMessageBox.information(
            self,
            t("dlg.env_saved_title"),
            t("dlg.env_saved_body", keys=saved_keys, path=str(target)),
        )
