"""Exchangeable graphic sets: neutral alpha masks for ``symbol`` and ``symbol_ext``.

A graphic set consists of alpha masks only - colours are applied by the
renderer. Layers:

``symbol``
    Main symbol (required).
``symbol_ext``
    Optional additional layer, drawn in the symbol colour when
    ``IconAppearance.symbol_ext`` is true.
``symbol_ext_clearance``
    Optional mask that is cut out of ``symbol`` while ``symbol_ext`` is shown,
    so both shapes stay separable although they share one colour.

All master masks of a set must have identical pixel dimensions. Symbol and
extension are scaled together, based on their *common* alpha bounding box,
proportionally and centred into the icon square minus a safety margin. The
background is never part of a graphic set; the renderer generates it.

Optionally a set provides hand-tuned masks for exact pixel sizes (``sizes`` in
the manifest). Such masks are used unchanged and must already contain the
final placement inside the ``size x size`` square.
"""

from __future__ import annotations

import json
import math
import os
from collections import OrderedDict
from importlib import resources
from pathlib import Path, PurePosixPath
from typing import Any, Mapping, Protocol

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter

from .errors import GraphicSetError

LAYER_SYMBOL = "symbol"
LAYER_SYMBOL_EXT = "symbol_ext"
LAYER_SYMBOL_EXT_CLEARANCE = "symbol_ext_clearance"
LAYERS = (LAYER_SYMBOL, LAYER_SYMBOL_EXT, LAYER_SYMBOL_EXT_CLEARANCE)

MANIFEST_FILE = "manifest.json"
MANIFEST_FORMAT = "dynamic-icon-engine.graphic-set"
MANIFEST_FORMAT_VERSION = 1

#: Safety margin per side as fraction of the icon size (1 px at 16 px).
DEFAULT_SAFETY_MARGIN = 1.0 / 16.0
MAX_SAFETY_MARGIN = 0.25

_MASK_FORMAT = QImage.Format.Format_ARGB32_Premultiplied
_MASK_CACHE_LIMIT = 64


class _Readable(Protocol):  # pathlib.Path and importlib.resources Traversable
    def joinpath(self, *parts: str) -> Any: ...


def safety_margin_px(size: int, safety_margin: float) -> int:
    """Margin in whole pixels per side for an icon of ``size`` pixels."""
    if safety_margin <= 0:
        return 0
    return max(1, int(size * safety_margin + 0.5))


def alpha_bounds(image: QImage) -> QRect | None:
    """Bounding box of all pixels with alpha > 0 (``None`` if fully transparent)."""
    alpha = image.convertToFormat(QImage.Format.Format_Alpha8)
    width, height, bpl = alpha.width(), alpha.height(), alpha.bytesPerLine()
    data = bytes(alpha.constBits())
    top = bottom = -1
    left, right = width, -1
    for y in range(height):
        row = data[y * bpl: y * bpl + width]
        stripped_left = row.lstrip(b"\x00")
        if not stripped_left:
            continue
        if top < 0:
            top = y
        bottom = y
        left = min(left, width - len(stripped_left))
        right = max(right, len(row.rstrip(b"\x00")) - 1)
    if top < 0:
        return None
    return QRect(left, top, right - left + 1, bottom - top + 1)


def alpha_values(image: QImage) -> bytes:
    """Row-major alpha bytes (``width * height``) of ``image``."""
    alpha = image.convertToFormat(QImage.Format.Format_Alpha8)
    width, bpl = alpha.width(), alpha.bytesPerLine()
    data = bytes(alpha.constBits())
    return b"".join(data[y * bpl: y * bpl + width] for y in range(alpha.height()))


def _to_mask(image: QImage, label: str) -> QImage:
    """Copy of ``image`` reduced to its alpha channel (white, premultiplied)."""
    if not isinstance(image, QImage):
        raise GraphicSetError(f"{label}: QImage erwartet, erhalten: {type(image).__name__}")
    if image.isNull():
        raise GraphicSetError(f"{label}: Bild ist leer oder konnte nicht dekodiert werden")
    if not image.hasAlphaChannel():
        raise GraphicSetError(f"{label}: Bild hat keinen Alphakanal (benötigt wird eine Alpha-Maske)")
    mask = QImage(image.size(), _MASK_FORMAT)
    if mask.isNull():
        raise GraphicSetError(f"{label}: Maske konnte nicht angelegt werden")
    mask.fill(QColor(255, 255, 255, 255))
    painter = QPainter(mask)
    try:
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        painter.drawImage(0, 0, image)
    finally:
        painter.end()
    return mask


def _square_crop(mask: QImage, bounds: QRect) -> QImage:
    """Square image (side = max(bounds w, h)) with ``bounds`` centred in it."""
    side = max(bounds.width(), bounds.height())
    x0 = bounds.x() + (bounds.width() - side) // 2
    y0 = bounds.y() + (bounds.height() - side) // 2
    square = QImage(side, side, _MASK_FORMAT)
    if square.isNull():
        raise GraphicSetError("Quadratischer Maskenzuschnitt konnte nicht angelegt werden")
    square.fill(Qt.GlobalColor.transparent)
    painter = QPainter(square)
    try:
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.drawImage(QPoint(-x0, -y0), mask)
    finally:
        painter.end()
    return square


def place_mask(normalized: QImage, size: int, safety_margin: float) -> QImage:
    """Scale a normalized square mask once into a ``size x size`` icon mask."""
    margin = safety_margin_px(size, safety_margin)
    content = size - 2 * margin
    if content < 1:
        raise GraphicSetError(f"Icongröße {size} px ist für den Sicherheitsabstand zu klein")
    scaled = normalized.scaled(
        content, content,
        Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation,
    ).convertToFormat(_MASK_FORMAT)
    if scaled.isNull():
        raise GraphicSetError(f"Maske für {size} px konnte nicht skaliert werden")
    result = QImage(size, size, _MASK_FORMAT)
    if result.isNull():
        raise GraphicSetError(f"Maske für {size} px konnte nicht angelegt werden")
    result.fill(Qt.GlobalColor.transparent)
    painter = QPainter(result)
    try:
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.drawImage(margin, margin, scaled)
    finally:
        painter.end()
    return result


class GraphicSet:
    """Validated, renderer-ready set of alpha masks.

    Construct it from :class:`QImage` objects (masks with alpha channel) or via
    :meth:`load` / :meth:`load_default`. Instances are immutable from the
    outside; computed per-size masks are cached (bounded).
    """

    def __init__(
        self,
        symbol: QImage,
        symbol_ext: QImage | None = None,
        symbol_ext_clearance: QImage | None = None,
        *,
        name: str = "custom",
        safety_margin: float = DEFAULT_SAFETY_MARGIN,
        size_masks: Mapping[str, Mapping[int, QImage]] | None = None,
        description: str = "",
    ) -> None:
        if not isinstance(safety_margin, (int, float)) or isinstance(safety_margin, bool) \
                or not math.isfinite(safety_margin) or not 0 <= safety_margin < MAX_SAFETY_MARGIN:
            raise GraphicSetError(
                f"safety_margin muss eine Zahl in [0, {MAX_SAFETY_MARGIN}) sein, erhalten: {safety_margin!r}"
            )
        if symbol_ext_clearance is not None and symbol_ext is None:
            raise GraphicSetError("symbol_ext_clearance ist nur zusammen mit symbol_ext erlaubt")
        if symbol is None:
            raise GraphicSetError("Ebene 'symbol': QImage erwartet, erhalten: NoneType")
        self._name = str(name)
        self._description = str(description)
        self._safety_margin = float(safety_margin)

        raw = {LAYER_SYMBOL: symbol, LAYER_SYMBOL_EXT: symbol_ext,
               LAYER_SYMBOL_EXT_CLEARANCE: symbol_ext_clearance}
        masks = {layer: _to_mask(img, f"Ebene '{layer}'") for layer, img in raw.items() if img is not None}
        source_size = masks[LAYER_SYMBOL].size()
        for layer, mask in masks.items():
            if mask.size() != source_size:
                raise GraphicSetError(
                    f"Ebene '{layer}' hat {mask.width()}x{mask.height()} px, erwartet "
                    f"{source_size.width()}x{source_size.height()} px wie 'symbol'"
                )
        symbol_bounds = alpha_bounds(masks[LAYER_SYMBOL])
        if symbol_bounds is None:
            raise GraphicSetError("Ebene 'symbol' ist vollständig transparent")
        union = QRect(symbol_bounds)
        if LAYER_SYMBOL_EXT in masks:
            ext_bounds = alpha_bounds(masks[LAYER_SYMBOL_EXT])
            if ext_bounds is None:
                raise GraphicSetError("Ebene 'symbol_ext' ist vollständig transparent")
            union = union.united(ext_bounds)
        # Clearance is a cut-out helper; it does not influence the geometry.
        self._source_size = (source_size.width(), source_size.height())
        self._content_bounds = (union.x(), union.y(), union.width(), union.height())
        self._normalized = {layer: _square_crop(mask, union) for layer, mask in masks.items()}

        self._size_masks: dict[tuple[str, int], QImage] = {}
        for layer, by_size in (size_masks or {}).items():
            if layer not in self._normalized:
                raise GraphicSetError(f"Größenspezifische Maske für unbekannte/fehlende Ebene '{layer}'")
            for size, image in by_size.items():
                if not isinstance(size, int) or isinstance(size, bool) or size < 1:
                    raise GraphicSetError(f"Ungültige Maskengröße {size!r} für Ebene '{layer}'")
                mask = _to_mask(image, f"Ebene '{layer}' ({size} px)")
                if mask.width() != size or mask.height() != size:
                    raise GraphicSetError(
                        f"Maske für Ebene '{layer}' ({size} px) hat {mask.width()}x{mask.height()} px"
                    )
                self._size_masks[(layer, size)] = mask
        self._cache: OrderedDict[tuple[str, int, bool], QImage] = OrderedDict()

    # -- properties -------------------------------------------------------
    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def has_symbol_ext(self) -> bool:
        return LAYER_SYMBOL_EXT in self._normalized

    @property
    def has_symbol_ext_clearance(self) -> bool:
        return LAYER_SYMBOL_EXT_CLEARANCE in self._normalized

    @property
    def safety_margin(self) -> float:
        return self._safety_margin

    @property
    def source_size(self) -> tuple[int, int]:
        """Pixel size of the master masks."""
        return self._source_size

    @property
    def content_bounds(self) -> tuple[int, int, int, int]:
        """Common alpha bounding box ``(x, y, w, h)`` of symbol and extension in the masters."""
        return self._content_bounds

    def tuned_sizes(self, layer: str = LAYER_SYMBOL) -> tuple[int, ...]:
        """Pixel sizes for which the set provides hand-tuned masks of ``layer``."""
        return tuple(sorted(size for (name, size) in self._size_masks if name == layer))

    # -- masks ------------------------------------------------------------
    def _remember(self, key: tuple[str, int, bool], image: QImage) -> QImage:
        self._cache[key] = image
        self._cache.move_to_end(key)
        while len(self._cache) > _MASK_CACHE_LIMIT:
            self._cache.popitem(last=False)
        return image

    def layer_mask(self, layer: str, size: int) -> QImage:
        """Alpha mask of one layer at ``size x size`` px (ARGB32 premultiplied, white)."""
        if layer not in self._normalized:
            raise GraphicSetError(f"Grafikset '{self._name}' enthält keine Ebene '{layer}'")
        if not isinstance(size, int) or isinstance(size, bool) or size < 1:
            raise GraphicSetError(f"Ungültige Icongröße: {size!r}")
        key = (layer, size, False)
        cached = self._cache.get(key)
        if cached is not None:
            self._cache.move_to_end(key)
            return cached
        tuned = self._size_masks.get((layer, size))
        mask = tuned if tuned is not None else place_mask(self._normalized[layer], size, self._safety_margin)
        return self._remember(key, mask)

    def foreground_mask(self, size: int, symbol_ext: bool) -> QImage:
        """Combined alpha mask of everything drawn in the symbol colour.

        Without extension this is the symbol mask. With extension the clearance
        mask is cut out of the symbol and the extension is added on top.
        """
        if symbol_ext and not self.has_symbol_ext:
            raise GraphicSetError(f"Grafikset '{self._name}' enthält keine Ebene 'symbol_ext'")
        if not symbol_ext:
            return self.layer_mask(LAYER_SYMBOL, size)
        key = ("<foreground>", size, True)
        cached = self._cache.get(key)
        if cached is not None:
            self._cache.move_to_end(key)
            return cached
        combined = self.layer_mask(LAYER_SYMBOL, size).copy()
        if combined.isNull():
            raise GraphicSetError(f"Vordergrundmaske für {size} px konnte nicht angelegt werden")
        clearance = self.layer_mask(LAYER_SYMBOL_EXT_CLEARANCE, size) if self.has_symbol_ext_clearance else None
        extension = self.layer_mask(LAYER_SYMBOL_EXT, size)
        painter = QPainter(combined)
        try:
            if clearance is not None:
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
                painter.drawImage(0, 0, clearance)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            painter.drawImage(0, 0, extension)
        finally:
            painter.end()
        return self._remember(key, combined)

    # -- loading ----------------------------------------------------------
    @classmethod
    def load(cls, location: str | os.PathLike[str] | _Readable) -> "GraphicSet":
        """Load a graphic set from a directory containing ``manifest.json``.

        ``location`` may be a path or an :mod:`importlib.resources` traversable
        (works inside wheels, zip imports and frozen applications). Raises
        :class:`GraphicSetError` with a readable message on any problem.
        """
        base = Path(location) if isinstance(location, (str, os.PathLike)) else location
        manifest = _read_manifest(base)
        layers = manifest["layers"]
        images: dict[str, QImage] = {}
        size_masks: dict[str, dict[int, QImage]] = {}
        for layer, spec in layers.items():
            images[layer] = _read_image(base, spec["file"], f"Ebene '{layer}'")
            for size_text, file_name in spec.get("sizes", {}).items():
                size = _size_from_key(size_text, f"layers.{layer}.sizes")
                size_masks.setdefault(layer, {})[size] = _read_image(
                    base, file_name, f"Ebene '{layer}' ({size} px)"
                )
        return cls(
            images[LAYER_SYMBOL],
            images.get(LAYER_SYMBOL_EXT),
            images.get(LAYER_SYMBOL_EXT_CLEARANCE),
            name=manifest.get("name", "unnamed"),
            safety_margin=manifest.get("safety_margin", DEFAULT_SAFETY_MARGIN),
            size_masks=size_masks,
            description=manifest.get("description", ""),
        )

    @classmethod
    def load_default(cls) -> "GraphicSet":
        """Load the bundled neutral default set (``resources/default``)."""
        return cls.load(default_graphic_set_location())


def default_graphic_set_location() -> Any:
    """Traversable of the bundled default graphic set directory."""
    return resources.files("dynamic_icon_engine").joinpath("resources", "default")


def _describe(base: Any, name: str) -> str:
    return str(base.joinpath(name))


def _size_from_key(size_text: object, field: str) -> int:
    """Parse an ASCII-decimal size key; reject Unicode digits as GraphicSetError."""
    if not isinstance(size_text, str) or not size_text.isascii() or not size_text.isdigit() \
            or int(size_text) < 1:
        raise GraphicSetError(f"Grafikset-Manifest: ungültige Größe {size_text!r} in {field}")
    return int(size_text)


def _safe_name(name: object, field: str) -> str:
    if not isinstance(name, str) or not name:
        raise GraphicSetError(f"Manifest: {field} muss ein Dateiname sein, erhalten: {name!r}")
    pure = PurePosixPath(name.replace("\\", "/"))
    if pure.is_absolute() or ".." in pure.parts or ":" in name or len(pure.parts) != 1:
        raise GraphicSetError(f"Manifest: {field} muss ein einfacher relativer Dateiname sein: {name!r}")
    return name


def _read_bytes(base: Any, name: str, label: str) -> bytes:
    try:
        return base.joinpath(name).read_bytes()
    except FileNotFoundError:
        raise GraphicSetError(f"{label}: Datei nicht gefunden: {_describe(base, name)}") from None
    except OSError as exc:
        raise GraphicSetError(f"{label}: Datei nicht lesbar: {_describe(base, name)} ({exc})") from None


def _read_image(base: Any, name: str, label: str) -> QImage:
    data = _read_bytes(base, name, label)
    image = QImage.fromData(data)
    if image.isNull():
        raise GraphicSetError(f"{label}: Bild defekt oder kein unterstütztes Format: {_describe(base, name)}")
    return image


def _read_manifest(base: Any) -> dict[str, Any]:
    data = _read_bytes(base, MANIFEST_FILE, "Grafikset-Manifest")
    try:
        manifest = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GraphicSetError(
            f"Grafikset-Manifest ist kein gültiges JSON: {_describe(base, MANIFEST_FILE)} ({exc})"
        ) from None
    if not isinstance(manifest, dict):
        raise GraphicSetError("Grafikset-Manifest: oberste Ebene muss ein JSON-Objekt sein")
    if manifest.get("format") != MANIFEST_FORMAT:
        raise GraphicSetError(f"Grafikset-Manifest: 'format' muss {MANIFEST_FORMAT!r} sein")
    if manifest.get("format_version") != MANIFEST_FORMAT_VERSION:
        raise GraphicSetError(
            f"Grafikset-Manifest: nicht unterstützte format_version {manifest.get('format_version')!r} "
            f"(unterstützt: {MANIFEST_FORMAT_VERSION})"
        )
    layers = manifest.get("layers")
    if not isinstance(layers, dict) or LAYER_SYMBOL not in layers:
        raise GraphicSetError("Grafikset-Manifest: 'layers' mit mindestens der Ebene 'symbol' fehlt")
    for layer, spec in layers.items():
        if layer not in LAYERS:
            raise GraphicSetError(
                f"Grafikset-Manifest: unbekannte Ebene {layer!r} (erlaubt: {', '.join(LAYERS)})"
            )
        if not isinstance(spec, dict):
            raise GraphicSetError(f"Grafikset-Manifest: Ebene {layer!r} muss ein Objekt sein")
        _safe_name(spec.get("file"), f"layers.{layer}.file")
        sizes = spec.get("sizes", {})
        if not isinstance(sizes, dict):
            raise GraphicSetError(f"Grafikset-Manifest: layers.{layer}.sizes muss ein Objekt sein")
        for size_text, file_name in sizes.items():
            _size_from_key(size_text, f"layers.{layer}.sizes")
            _safe_name(file_name, f"layers.{layer}.sizes.{size_text}")
    return manifest
