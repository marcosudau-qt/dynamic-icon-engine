"""Standalone test window. Uses only the public engine API and simulated appearances."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPlainTextEdit, QPushButton, QScrollArea, QSpinBox,
    QSizePolicy, QSystemTrayIcon, QTabWidget, QVBoxLayout, QWidget,
)

from dynamic_icon_engine import (
    ANIMATION_NONE, AnimationDefinition, DynamicIconEngineError, IconAppearance, IconController,
    IconRenderer, normalize_hex_color,
)

from .palette import PROPOSALS, SURROUNDINGS, TEST_CASES, contrast_ratio

PREVIEW_SIZES = (16, 20, 24, 32, 64)
ZOOM_SIZES = (16, 20, 24)
ZOOM = 6
CUSTOM_NAME = "custom"


def exact_pixmap(icon_or_image: QIcon | QImage, size: int, widget: QWidget) -> QPixmap:
    """Pixmap that occupies exactly ``size`` physical pixels on the widget's screen."""
    if isinstance(icon_or_image, QIcon):
        pixmap = icon_or_image.pixmap(QSize(size, size), 1.0)
    else:
        pixmap = QPixmap.fromImage(icon_or_image)
    pixmap.setDevicePixelRatio(widget.devicePixelRatioF())
    return pixmap


def zoomed_pixmap(icon: QIcon, size: int, factor: int) -> QPixmap:
    image = icon.pixmap(QSize(size, size), 1.0).toImage()
    return QPixmap.fromImage(image.scaled(size * factor, size * factor,
                                          Qt.AspectRatioMode.IgnoreAspectRatio,
                                          Qt.TransformationMode.FastTransformation))


class ColorField(QWidget):
    """Hex input plus colour dialog button."""

    changed = Signal()

    def __init__(self, value: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.edit = QLineEdit(value)
        self.edit.setMaxLength(7)
        self.edit.setFixedWidth(90)
        self.swatch = QPushButton("Wählen …")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.edit)
        layout.addWidget(self.swatch)
        layout.addStretch(1)
        self.edit.editingFinished.connect(self.changed)
        self.swatch.clicked.connect(self._pick)

    def text(self) -> str:
        return self.edit.text()

    def set_text(self, value: str) -> None:
        self.edit.setText(value)

    def _pick(self) -> None:
        try:
            initial = QColor(normalize_hex_color(self.edit.text()))
        except DynamicIconEngineError:
            initial = QColor("#000000")
        color = QColorDialog.getColor(initial, self, "Farbe wählen")
        if color.isValid():
            self.edit.setText(color.name(QColor.NameFormat.HexRgb).upper())
            self.changed.emit()


class Surrounding(QFrame):
    """Icon previews at real pixel sizes on a fixed surrounding colour."""

    def __init__(self, title: str, color: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        text_color = "#000000" if color.upper() in ("#F3F3F3", "#FFFFFF") else "#FFFFFF"
        self.setStyleSheet(f"Surrounding {{ background: {color}; border-radius: 6px; }}"
                           f" QLabel {{ color: {text_color}; background: transparent; }}")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Umgebung {title} ({color})"))
        row = QHBoxLayout()
        self.labels: dict[int, QLabel] = {}
        for size in PREVIEW_SIZES:
            box = QVBoxLayout()
            label = QLabel()
            label.setFixedSize(68, 68)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.addWidget(label)
            caption = QLabel(f"{size} px")
            caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.addWidget(caption)
            row.addLayout(box)
            self.labels[size] = label
        zoom_row = QHBoxLayout()
        self.zoom_labels: dict[int, QLabel] = {}
        for size in ZOOM_SIZES:
            label = QLabel()
            label.setToolTip(f"{size} px, {ZOOM}x vergrößert (Nearest Neighbour)")
            zoom_row.addWidget(label)
            self.zoom_labels[size] = label
        zoom_row.addStretch(1)
        layout.addLayout(row)
        layout.addWidget(QLabel(f"16/20/24 px, {ZOOM}x vergrößert"))
        layout.addLayout(zoom_row)

    def show_icon(self, icon: QIcon) -> None:
        for size, label in self.labels.items():
            label.setPixmap(exact_pixmap(icon, size, self))
        for size, label in self.zoom_labels.items():
            label.setPixmap(zoomed_pixmap(icon, size, ZOOM))


class ComparisonView(QWidget):
    """Static comparison of all reference cases at real sizes (plus minimum-opacity frame)."""

    def __init__(self, renderer: IconRenderer, controller: IconController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._renderer = renderer
        self._controller = controller
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll, 1)
        content = QWidget()
        scroll.setWidget(content)
        self.grid = QGridLayout(content)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        headers = ["Testfall (nur Host-Referenz)", "Hintergrund / Symbol", "Kontrast", "Animation",
                   "hell: 16 20 24 32", "dunkel: 16 20 24 32", "Min-Frame (hell/dunkel)", "16 / 24 px ×3"]
        for col, text in enumerate(headers):
            label = QLabel(f"<b>{text}</b>")
            self.grid.addWidget(label, 0, col)
        self._cells: list[tuple[int, object]] = []
        for row, case in enumerate(TEST_CASES, start=1):
            a = case.appearance()
            self.grid.addWidget(QLabel(case.name), row, 0)
            ext = " + Ext" if a.symbol_ext else ""
            self.grid.addWidget(QLabel(f"{a.background_color} / {a.symbol_color}{ext}"), row, 1)
            self.grid.addWidget(QLabel(f"{contrast_ratio(a.background_color, a.symbol_color):.2f}:1"), row, 2)
            self.grid.addWidget(QLabel(a.animation), row, 3)
            self._cells.append((row, a))
        notes = QPlainTextEdit()
        notes.setReadOnly(True)
        notes.setPlainText(
            "Kontrast = WCAG-Luminanzkontrast Hintergrund/Symbol (sagt nichts über Farbtonunterschiede; "
            "keine Farbblindheitsgarantie).\n\nVorschläge (Bedeutung unverändert):\n"
            + "\n".join(f"- {title}: {text}" for title, text in PROPOSALS)
        )
        notes.setFixedHeight(150)
        outer.addWidget(notes)
        self.refresh()

    def _strip(self, a: IconAppearance, color: str, opacity: float, sizes=(16, 20, 24, 32)) -> QWidget:
        frame = QFrame()
        frame.setStyleSheet(f"background: {color};")
        frame.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(6, 4, 6, 4)
        for size in sizes:
            label = QLabel()
            label.setPixmap(exact_pixmap(self._renderer.render_image(a, size, background_opacity=opacity), size, self))
            layout.addWidget(label)
        return frame

    def refresh(self) -> None:
        registry = self._controller.registry
        for row, a in self._cells:
            for col in (4, 5, 6, 7):
                item = self.grid.itemAtPosition(row, col)
                if item is not None and item.widget() is not None:
                    item.widget().deleteLater()
            self.grid.addWidget(self._strip(a, SURROUNDINGS["hell"], 1.0), row, 4)
            self.grid.addWidget(self._strip(a, SURROUNDINGS["dunkel"], 1.0), row, 5)
            definition = registry.get(a.animation) if a.animation in registry else None
            if definition is not None:
                both = QWidget()
                layout = QHBoxLayout(both)
                layout.setContentsMargins(0, 0, 0, 0)
                for color in SURROUNDINGS.values():
                    layout.addWidget(self._strip(a, color, definition.min_opacity, sizes=(16, 24)))
                self.grid.addWidget(both, row, 6)
            else:
                self.grid.addWidget(QLabel("–"), row, 6)
            zoom = QWidget()
            layout = QHBoxLayout(zoom)
            layout.setContentsMargins(0, 0, 0, 0)
            icon = self._renderer.render_icon(a)
            for size in (16, 24):
                label = QLabel()
                label.setPixmap(zoomed_pixmap(icon, size, 3))
                layout.addWidget(label)
            self.grid.addWidget(zoom, row, 7)


class TestLabWindow(QMainWindow):
    """Small test lab: appearance inputs, animation parameters, previews, comparison, tray test."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Dynamic Icon Engine – Testlabor")
        self.controller = IconController(parent=self)
        self.renderer = self.controller.renderer
        self._tray: QSystemTrayIcon | None = None

        tabs = QTabWidget()
        self.setCentralWidget(tabs)
        self.tabs = tabs
        tabs.addTab(self._build_preview_tab(), "Vorschau")
        self.comparison = ComparisonView(self.renderer, self.controller)
        tabs.addTab(self.comparison, "Vergleich Farbkombinationen")

        self.controller.iconChanged.connect(self._on_icon)
        self.controller.animationFinished.connect(lambda: self._set_status("Endliche Animation beendet."))
        self._load_definition_into_inputs("pulse_slow")
        self.apply_case(0)

    # -- UI construction ---------------------------------------------------
    def _build_preview_tab(self) -> QWidget:
        page = QWidget()
        root = QHBoxLayout(page)
        left = QVBoxLayout()
        root.addLayout(left, 0)

        look = QGroupBox("Darstellung (IconAppearance)")
        form = QFormLayout(look)
        self.case_combo = QComboBox()
        self.case_combo.addItems([c.name for c in TEST_CASES])
        self.case_combo.activated.connect(self.apply_case)
        form.addRow("Testfall laden", self.case_combo)
        self.bg_field = ColorField("#103C85")
        self.fg_field = ColorField("#FFFFFF")
        self.bg_field.changed.connect(self.apply_appearance)
        self.fg_field.changed.connect(self.apply_appearance)
        form.addRow("background_color", self.bg_field)
        form.addRow("symbol_color", self.fg_field)
        self.ext_box = QCheckBox("symbol_ext anzeigen")
        self.ext_box.toggled.connect(self.apply_appearance)
        form.addRow("", self.ext_box)
        self.anim_combo = QComboBox()
        self.anim_combo.addItems(self.controller.registry.names())
        self.anim_combo.activated.connect(self._on_animation_selected)
        form.addRow("animation", self.anim_combo)
        left.addWidget(look)

        params = QGroupBox(f"Animationsparameter (eigene Definition '{CUSTOM_NAME}')")
        pform = QFormLayout(params)
        self.min_spin = QDoubleSpinBox(decimals=2, minimum=0.0, maximum=1.0, singleStep=0.05)
        self.max_spin = QDoubleSpinBox(decimals=2, minimum=0.0, maximum=1.0, singleStep=0.05)
        self.period_spin = QSpinBox(minimum=200, maximum=20000, singleStep=100, suffix=" ms")
        self.period_spin.setToolTip("Untergrenze 200 ms in der Demo: keine schnellen Stroboskope")
        self.hold_spin = QSpinBox(minimum=0, maximum=19999, singleStep=20, suffix=" ms")
        self.transition_combo = QComboBox()
        self.transition_combo.addItems(["smooth", "step"])
        self.reps_spin = QSpinBox(minimum=0, maximum=100)
        self.reps_spin.setSpecialValueText("endlos (None)")
        pform.addRow("min_opacity", self.min_spin)
        pform.addRow("max_opacity", self.max_spin)
        pform.addRow("period_ms", self.period_spin)
        pform.addRow("hold_max_ms", self.hold_spin)
        pform.addRow("transition", self.transition_combo)
        pform.addRow("repetitions", self.reps_spin)
        apply_custom = QPushButton(f"Als '{CUSTOM_NAME}' registrieren und anwenden")
        apply_custom.clicked.connect(self.apply_custom_definition)
        pform.addRow(apply_custom)
        left.addWidget(params)

        actions = QHBoxLayout()
        replay = QPushButton("Replay")
        replay.clicked.connect(self._replay)
        stop = QPushButton("Animation stoppen")
        stop.clicked.connect(self.controller.stop_animation)
        actions.addWidget(replay)
        actions.addWidget(stop)
        left.addLayout(actions)

        extras = QGroupBox("Optional")
        eform = QVBoxLayout(extras)
        self.window_icon_box = QCheckBox("Fenstericon folgt dem Icon (setWindowIcon)")
        self.window_icon_box.setChecked(True)
        eform.addWidget(self.window_icon_box)
        self.tray_button = QPushButton("Temporären Tray-Test starten")
        self.tray_button.clicked.connect(self.toggle_tray)
        eform.addWidget(self.tray_button)
        left.addWidget(extras)

        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setMinimumWidth(360)
        left.addWidget(self.status)
        left.addStretch(1)

        right = QVBoxLayout()
        root.addLayout(right, 1)
        self.surroundings = [Surrounding(name, color) for name, color in SURROUNDINGS.items()]
        for widget in self.surroundings:
            right.addWidget(widget)
        self.state_label = QLabel()
        right.addWidget(self.state_label)
        right.addStretch(1)
        return page

    # -- actions -------------------------------------------------------------
    def _set_status(self, text: str, error: bool = False) -> None:
        self.status.setStyleSheet("color: #C62828;" if error else "")
        self.status.setText(text)

    def current_appearance(self) -> IconAppearance:
        return IconAppearance(self.bg_field.text(), self.fg_field.text(), self.ext_box.isChecked(),
                              self.anim_combo.currentText())

    def apply_appearance(self) -> None:
        try:
            changed = self.controller.set_appearance(self.current_appearance())
        except DynamicIconEngineError as exc:
            self._set_status(f"Ungültig, letzter gültiger Zustand bleibt: {exc}", error=True)
            return
        self._set_status("Übernommen." if changed else "Unverändert (idempotent, keine Neuanimation).")

    def apply_case(self, index: int) -> None:
        case = TEST_CASES[index]
        a = case.appearance()
        self.case_combo.setCurrentIndex(index)
        self.bg_field.set_text(a.background_color)
        self.fg_field.set_text(a.symbol_color)
        self.ext_box.blockSignals(True)
        self.ext_box.setChecked(a.symbol_ext)
        self.ext_box.blockSignals(False)
        self.anim_combo.setCurrentText(a.animation)
        self._load_definition_into_inputs(a.animation)
        self.apply_appearance()

    def _on_animation_selected(self) -> None:
        self._load_definition_into_inputs(self.anim_combo.currentText())
        self.apply_appearance()

    def _load_definition_into_inputs(self, name: str) -> None:
        if name == ANIMATION_NONE or name not in self.controller.registry:
            return
        d = self.controller.registry.get(name)
        self.min_spin.setValue(d.min_opacity)
        self.max_spin.setValue(d.max_opacity)
        self.period_spin.setValue(d.period_ms)
        self.hold_spin.setValue(d.hold_max_ms)
        self.transition_combo.setCurrentText(d.transition)
        self.reps_spin.setValue(d.repetitions or 0)

    def apply_custom_definition(self) -> None:
        try:
            definition = AnimationDefinition(
                min_opacity=self.min_spin.value(), max_opacity=self.max_spin.value(),
                period_ms=self.period_spin.value(), transition=self.transition_combo.currentText(),
                repetitions=self.reps_spin.value() or None, hold_max_ms=self.hold_spin.value(),
            )
            self.controller.registry.register(CUSTOM_NAME, definition, replace=True)
        except DynamicIconEngineError as exc:
            self._set_status(f"Animationsdefinition ungültig: {exc}", error=True)
            return
        if self.anim_combo.findText(CUSTOM_NAME) < 0:
            self.anim_combo.addItem(CUSTOM_NAME)
        self.anim_combo.setCurrentText(CUSTOM_NAME)
        self.apply_appearance()
        self.controller.replay()  # pick up the (re-)registered definition
        self._set_status(f"'{CUSTOM_NAME}' registriert und gestartet: {definition}")

    def _replay(self) -> None:
        try:
            started = self.controller.replay()
        except DynamicIconEngineError as exc:
            self._set_status(str(exc), error=True)
            return
        self._set_status("Replay gestartet." if started else "Kein Replay (animation = none).")

    def toggle_tray(self) -> None:
        if self._tray is not None:
            self.remove_tray()
            return
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self._set_status("Kein System-Tray verfügbar.", error=True)
            return
        self._tray = QSystemTrayIcon(self.controller.icon(), self)
        self._tray.setToolTip("Dynamic Icon Engine – temporärer Tray-Test")
        self.controller.iconChanged.connect(self._tray.setIcon)
        self._tray.show()
        self.tray_button.setText("Tray-Test beenden (Icon entfernen)")
        self._set_status("Temporäres Tray-Icon angezeigt; wird beim Beenden entfernt.")

    def remove_tray(self) -> None:
        if self._tray is None:
            return
        self.controller.iconChanged.disconnect(self._tray.setIcon)
        self._tray.hide()
        self._tray.deleteLater()
        self._tray = None
        self.tray_button.setText("Temporären Tray-Test starten")

    def _on_icon(self, icon: QIcon) -> None:
        for widget in self.surroundings:
            widget.show_icon(icon)
        if self.window_icon_box.isChecked():
            self.setWindowIcon(icon)
        state = "läuft" if self.controller.is_animating else "statisch"
        self.state_label.setText(
            f"Animation: {state} · Hintergrunddeckkraft {self.controller.background_opacity:.2f}"
        )

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        self.remove_tray()
        self.controller.dispose()
        super().closeEvent(event)
