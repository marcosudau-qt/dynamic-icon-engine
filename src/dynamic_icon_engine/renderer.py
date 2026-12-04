"""Static rendering: appearance + background opacity -> QImage / QIcon.

The default background is a full square. The optional circle profile draws
only a coloured disk and a fixed outline. Only the fill opacity is variable.
In the default profile the foreground is the graphic set's alpha mask
filled with the symbol colour and composed with premultiplied source-over, so
fully opaque symbol pixels stay exactly the symbol colour at 100 % alpha.
"""

from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass
from typing import Iterable

from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QImage, QPainter, QPen, QPixmap

from .appearance import IconAppearance, hex_to_rgb, normalize_appearance_colors, normalize_hex_color
from .errors import InvalidAppearanceError
from .graphic_set import GraphicSet

#: Pixel sizes contained in every rendered QIcon.
DEFAULT_SIZES: tuple[int, ...] = (16, 20, 24, 32, 48, 64, 128, 256)
DEFAULT_MAX_CACHED_ICONS = 64
_LAYER_CACHE_LIMIT = 96
_IMAGE_FORMAT = QImage.Format.Format_ARGB32_Premultiplied


def opacity_to_alpha(opacity: float) -> int:
    """Map a background opacity in ``[0, 1]`` to the 8-bit alpha actually rendered."""
    return int(round(opacity * 255.0))


@dataclass(frozen=True)
class CircleProfile:
    """Standalone disk on transparency, with an optional fixed-width outline.

    The inset scales with icon size. Outline width is in pixels at each
    rendered size and outline opacity is independent of the fill.
    """

    border_color: str | None = None
    border_width: int = 1

    def __post_init__(self) -> None:
        if self.border_color is not None:
            object.__setattr__(self, "border_color", normalize_hex_color(self.border_color))
        if type(self.border_width) is not int or self.border_width < 1:
            raise ValueError("border_width muss eine positive Ganzzahl sein")


class IconRenderer:
    """Renders icons of one graphic set. Use only from the GUI thread.

    ``render_icon`` needs a ``QGuiApplication`` and its GUI thread (QPixmap).
    ``render_image`` works with QImage only, without an application. Use a
    separate renderer per thread. Rendered QIcons are kept in a bounded LRU cache
    (``max_cached_icons`` entries); coloured foreground layers in a second
    bounded cache. No file I/O and no high-resolution scaling happen here once
    a size has been prepared by the graphic set.
    """

    def __init__(self, graphic_set: GraphicSet | None = None, *,
                 sizes: Iterable[int] = DEFAULT_SIZES,
                 max_cached_icons: int = DEFAULT_MAX_CACHED_ICONS,
                 profile: CircleProfile | None = None) -> None:
        if profile is not None and not isinstance(profile, CircleProfile):
            raise TypeError("profile muss ein CircleProfile sein")
        if profile is not None and graphic_set is not None:
            raise ValueError("CircleProfile benötigt kein Grafikset")
        if graphic_set is not None and not isinstance(graphic_set, GraphicSet):
            raise TypeError("graphic_set muss ein GraphicSet sein")
        self._profile = profile
        self._graphic_set = (graphic_set or GraphicSet.load_default()) if profile is None else None
        size_list = tuple(sorted(set(sizes)))
        if not size_list or any(not isinstance(s, int) or isinstance(s, bool) or s < 1 for s in size_list):
            raise ValueError(f"sizes muss positive Ganzzahlen enthalten, erhalten: {sizes!r}")
        if isinstance(max_cached_icons, bool) or not isinstance(max_cached_icons, int) or max_cached_icons < 0:
            raise ValueError("max_cached_icons muss eine Ganzzahl >= 0 sein (bool ist nicht zulässig)")
        self._sizes = size_list
        self._max_cached_icons = max_cached_icons
        self._icons: OrderedDict[tuple, QIcon] = OrderedDict()
        self._layers: OrderedDict[tuple, QImage] = OrderedDict()
        # Prepare all masks once, so later frames never scale masters.
        if self._graphic_set is not None:
            for size in self._sizes:
                self._graphic_set.foreground_mask(size, False)
                if self._graphic_set.has_symbol_ext:
                    self._graphic_set.foreground_mask(size, True)

    @property
    def graphic_set(self) -> GraphicSet | None:
        return self._graphic_set

    @property
    def sizes(self) -> tuple[int, ...]:
        return self._sizes

    @property
    def max_cached_icons(self) -> int:
        return self._max_cached_icons

    @property
    def cached_icon_count(self) -> int:
        return len(self._icons)

    def clear_cache(self) -> None:
        self._icons.clear()
        self._layers.clear()

    def validate(self, appearance: IconAppearance) -> IconAppearance:
        """Normalized copy of ``appearance``; raises :class:`InvalidAppearanceError`.

        Checks colours, ``symbol_ext`` type and that the graphic set has an
        extension layer when ``symbol_ext`` is true. The animation name is not
        interpreted by the renderer.
        """
        normalized = normalize_appearance_colors(appearance)
        if self._graphic_set is None:
            if normalized.symbol_ext:
                raise InvalidAppearanceError("CircleProfile hat keine Ebene 'symbol_ext'")
            return normalized
        if normalized.symbol_ext and not self._graphic_set.has_symbol_ext:
            raise InvalidAppearanceError(
                f"symbol_ext=True, aber Grafikset '{self._graphic_set.name}' hat keine Ebene 'symbol_ext'"
            )
        return normalized

    @staticmethod
    def _check_opacity(opacity: float) -> float:
        if not isinstance(opacity, (int, float)) or isinstance(opacity, bool) \
                or not math.isfinite(opacity) or not 0.0 <= opacity <= 1.0:
            raise ValueError(f"background_opacity muss in [0, 1] liegen, erhalten: {opacity!r}")
        return float(opacity)

    def _foreground(self, symbol_color: str, symbol_ext: bool, size: int) -> QImage:
        assert self._graphic_set is not None
        key = (symbol_color, symbol_ext, size)
        layer = self._layers.get(key)
        if layer is not None:
            self._layers.move_to_end(key)
            return layer
        mask = self._graphic_set.foreground_mask(size, symbol_ext)
        layer = QImage(size, size, _IMAGE_FORMAT)
        if layer.isNull():
            raise ValueError(f"size {size!r}: QImage konnte nicht angelegt werden")
        layer.fill(QColor(*hex_to_rgb(symbol_color)))
        painter = QPainter(layer)
        try:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            painter.drawImage(0, 0, mask)
        finally:
            painter.end()
        self._layers[key] = layer
        while len(self._layers) > _LAYER_CACHE_LIMIT:
            self._layers.popitem(last=False)
        return layer

    def _compose(self, a: IconAppearance, size: int, alpha: int) -> QImage:
        image = QImage(size, size, _IMAGE_FORMAT)
        if image.isNull():
            raise ValueError(f"size {size!r}: QImage konnte nicht angelegt werden")
        if self._profile is not None:
            image.fill(Qt.GlobalColor.transparent)
            painter = QPainter(image)
            try:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                border = self._profile.border_color
                painter.setPen(Qt.PenStyle.NoPen if border is None
                               else QPen(QColor(border), self._profile.border_width))
                painter.setBrush(QColor(*hex_to_rgb(a.background_color), alpha))
                margin = min(max(2, size // 8), (size - 1) // 2)
                diameter = size - 2 * margin
                painter.drawEllipse(margin, margin, diameter, diameter)
            finally:
                painter.end()
            return image
        image.fill(QColor(*hex_to_rgb(a.background_color), alpha))
        # Resolve the foreground *before* opening the painter: a GraphicSetError
        # must never escape while a paint device is still active (Qt aborts).
        foreground = self._foreground(a.symbol_color, a.symbol_ext, size)
        painter = QPainter(image)
        try:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            painter.drawImage(0, 0, foreground)
        finally:
            painter.end()
        return image

    def render_image(self, appearance: IconAppearance, size: int, *,
                     background_opacity: float = 1.0) -> QImage:
        """Render one ``size x size`` image (``Format_ARGB32_Premultiplied``)."""
        a = self.validate(appearance)
        alpha = opacity_to_alpha(self._check_opacity(background_opacity))
        if not isinstance(size, int) or isinstance(size, bool) or size < 1:
            raise ValueError(f"size muss eine positive Ganzzahl sein, erhalten: {size!r}")
        return self._compose(a, size, alpha)

    def render_icon(self, appearance: IconAppearance, *, background_opacity: float = 1.0,
                    cache: bool = True) -> QIcon:
        """Render a QIcon with one pixmap per configured size.

        Requires a ``QGuiApplication`` and its GUI thread. With ``cache=True`` the icon is stored in
        the bounded LRU cache keyed by colours, ``symbol_ext`` and the rendered
        8-bit background alpha.
        """
        app = QGuiApplication.instance()
        if not isinstance(app, QGuiApplication):
            raise RuntimeError("render_icon benötigt eine bestehende QGuiApplication/QApplication")
        if QThread.currentThread() is not app.thread():
            raise RuntimeError("render_icon darf nur im GUI-Thread verwendet werden")
        a = self.validate(appearance)
        alpha = opacity_to_alpha(self._check_opacity(background_opacity))
        key = (a.background_color, a.symbol_color, a.symbol_ext, alpha)
        icon = self._icons.get(key)
        if icon is not None:
            self._icons.move_to_end(key)
            return QIcon(icon)
        icon = QIcon()
        for size in self._sizes:
            icon.addPixmap(QPixmap.fromImage(self._compose(a, size, alpha)))
        if cache and self._max_cached_icons > 0:
            self._icons[key] = icon
            while len(self._icons) > self._max_cached_icons:
                self._icons.popitem(last=False)
        return QIcon(icon)
