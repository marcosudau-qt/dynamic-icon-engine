"""Neutral demo graphic set, drawn at runtime with QPainter (no image files needed).

Shared helper of the examples, not an example on its own. It shows what a host
has to provide for its own graphic set: alpha masks with identical pixel size.

* ``symbol``               - a ring with a dot in the centre (required layer)
* ``symbol_ext``           - a diagonal bar (optional extension layer)
* ``symbol_ext_clearance`` - the same bar, wider; it is cut out of the symbol while
  the extension is visible, so ring and bar stay separable in one colour

Colours do not matter: only the alpha channel of a mask is used.
"""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen

from dynamic_icon_engine import GraphicSet

MASTER_SIZE = 256
BAR_WIDTH = 30
CLEARANCE_WIDTH = 66
BAR_START = QPointF(52, 204)
BAR_END = QPointF(204, 52)


def _empty_mask() -> QImage:
    image = QImage(MASTER_SIZE, MASTER_SIZE, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    return image


def draw_symbol() -> QImage:
    """Ring with a centre dot."""
    image = _empty_mask()
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("white"), 36))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(QPointF(128, 128), 98, 98)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("white"))
    painter.drawEllipse(QPointF(128, 128), 38, 38)
    painter.end()
    return image


def _draw_bar(width: int) -> QImage:
    image = _empty_mask()
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("white"), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(BAR_START, BAR_END)
    painter.end()
    return image


def draw_extension() -> QImage:
    """Diagonal bar, drawn in the symbol colour when ``symbol_ext=True``."""
    return _draw_bar(BAR_WIDTH)


def draw_clearance() -> QImage:
    """Wider bar that is cut out of the symbol while the extension is shown."""
    return _draw_bar(CLEARANCE_WIDTH)


def create_demo_graphic_set() -> GraphicSet:
    """Build the demo set directly from QImages."""
    return GraphicSet(draw_symbol(), draw_extension(), draw_clearance(), name="demo-ring")


def write_demo_graphic_set(directory: str | Path) -> Path:
    """Write the demo set as PNG masks plus ``manifest.json`` into ``directory``."""
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    for file_name, image in (("symbol.png", draw_symbol()), ("symbol_ext.png", draw_extension()),
                             ("symbol_ext_clearance.png", draw_clearance())):
        if not image.save(str(target / file_name)):
            raise OSError(f"Konnte {target / file_name} nicht schreiben")
    manifest = {
        "format": "dynamic-icon-engine.graphic-set",
        "format_version": 1,
        "name": "demo-ring",
        "description": "Neutrales Beispiel-Grafikset: Ring mit Punkt und diagonalem Balken.",
        "safety_margin": 0.0625,
        "layers": {
            "symbol": {"file": "symbol.png"},
            "symbol_ext": {"file": "symbol_ext.png"},
            "symbol_ext_clearance": {"file": "symbol_ext_clearance.png"},
        },
    }
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
    return target
