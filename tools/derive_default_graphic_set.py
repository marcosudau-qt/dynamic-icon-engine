"""Derive the bundled neutral default graphic set from the original PNG layers.

Developer tool (not part of the wheel). Reads unchanged, privately held original
PNGs from a configurable source directory (``--source-dir``, default ``quellen``)
and writes small alpha masks plus ``manifest.json`` to
``src/dynamic_icon_engine/resources/default``. Originals are only read; they are
never copied into the package or modified.

Derivation:
1. Only the alpha channel of the originals is used (colour/gradient is dropped).
2. Symbol and extension are cropped together to their common alpha bounding box,
   padded to a square and scaled once (area averaging) to a 512 px master.
3. ``symbol_ext_clearance`` = extension dilated by a gap radius; the renderer
   cuts it out of the symbol while the extension is visible.
4. For 16/20/24/32 px hand-tuned masks are produced: the strokes are thickened
   slightly in master resolution (expressed in target pixels) and a wider gap is
   used, then each mask is scaled exactly once to its final size.

Usage:  python tools/derive_default_graphic_set.py [--preview DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dynamic_icon_engine.graphic_set import (  # noqa: E402
    DEFAULT_SAFETY_MARGIN, MANIFEST_FORMAT, MANIFEST_FORMAT_VERSION,
    _square_crop, _to_mask, alpha_bounds, place_mask, safety_margin_px,
)

#: Default private source directory; override with ``--source-dir``.
SOURCE_DIR = ROOT / "quellen"
SOURCE_SYMBOL_NAME = "symbol_original.png"
SOURCE_EXT_NAME = "symbol_ext_original.png"
TARGET = ROOT / "src" / "dynamic_icon_engine" / "resources" / "default"

MASTER = 512
#: Gap between extension and symbol for generic sizes, in master pixels.
MASTER_GAP = 20
#: Hand-tuned sizes: (symbol thickening, extension thickening, gap, one_sided) in *target* pixels.
#: one_sided: the gap is only cut on the upper-right side of the diagonal bar, which
#: keeps the crossing band narrow enough to stay readable at tray sizes.
TUNED = {
    16: (0.22, 0.32, 1.00, True),
    20: (0.18, 0.28, 1.00, True),
    24: (0.14, 0.22, 1.05, True),
    32: (0.08, 0.12, 1.10, False),
}
#: Direction (unit vector) of the one-sided gap: perpendicular to the bar, towards upper right.
GAP_DIRECTION = (math.sqrt(0.5), -math.sqrt(0.5))


def dilate(mask: QImage, radius: float) -> QImage:
    """Morphological dilation by ``radius`` px (union of disc-shifted copies)."""
    if radius <= 0:
        return QImage(mask)
    out = QImage(mask.size(), mask.format())
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Lighten)
    r = int(math.ceil(radius))
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= radius * radius:
                painter.drawImage(dx, dy, mask)
    painter.end()
    return out


def sweep(mask: QImage, direction: tuple[float, float], length: float, round_radius: float) -> QImage:
    """Union of ``mask`` shifted along ``direction`` over ``length`` px, slightly rounded."""
    out = QImage(mask.size(), mask.format())
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Lighten)
    steps = max(1, int(math.ceil(length)))
    for i in range(steps + 1):
        d = length * i / steps
        painter.drawImage(int(round(direction[0] * d)), int(round(direction[1] * d)), mask)
    painter.end()
    return dilate(out, round_radius)


def scale(mask: QImage, side: int) -> QImage:
    return mask.scaled(side, side, Qt.AspectRatioMode.IgnoreAspectRatio,
                       Qt.TransformationMode.SmoothTransformation).convertToFormat(mask.format())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(image: QImage, name: str, written: list[str]) -> str:
    path = TARGET / name
    if not image.save(str(path), "PNG"):
        raise SystemExit(f"Konnte {path} nicht schreiben")
    written.append(name)
    return name


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--preview", type=Path, help="write an 8x magnified preview sheet into this directory")
    parser.add_argument("--source-dir", type=Path, default=SOURCE_DIR,
                        help="private directory with the unchanged original PNGs (default: quellen)")
    parser.add_argument("--source-symbol", default=SOURCE_SYMBOL_NAME,
                        help=f"symbol master file inside --source-dir (default: {SOURCE_SYMBOL_NAME})")
    parser.add_argument("--source-ext", default=SOURCE_EXT_NAME,
                        help=f"extension master file inside --source-dir (default: {SOURCE_EXT_NAME})")
    args = parser.parse_args()
    source_symbol = args.source_dir / args.source_symbol
    source_ext = args.source_dir / args.source_ext
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)  # noqa: F841

    symbol = _to_mask(QImage(str(source_symbol)), "symbol")
    ext = _to_mask(QImage(str(source_ext)), "symbol_ext")
    union = alpha_bounds(symbol).united(alpha_bounds(ext))
    sym_sq = _square_crop(symbol, union)
    ext_sq = _square_crop(ext, union)

    TARGET.mkdir(parents=True, exist_ok=True)
    for old in TARGET.glob("*.png"):
        old.unlink()
    written: list[str] = []

    sym_master = scale(sym_sq, MASTER)
    ext_master = scale(ext_sq, MASTER)
    clear_master = dilate(ext_master, MASTER_GAP)
    layers = {
        "symbol": {"file": save(sym_master, "symbol.png", written), "sizes": {}},
        "symbol_ext": {"file": save(ext_master, "symbol_ext.png", written), "sizes": {}},
        "symbol_ext_clearance": {"file": save(clear_master, "symbol_ext_clearance.png", written), "sizes": {}},
    }

    for size, (sym_t, ext_t, gap_t, one_sided) in TUNED.items():
        content = size - 2 * safety_margin_px(size, DEFAULT_SAFETY_MARGIN)
        per_px = MASTER / content  # master pixels per target pixel
        sym_d = dilate(sym_master, sym_t * per_px)
        ext_d = dilate(ext_master, ext_t * per_px)
        if one_sided:
            clr_d = sweep(ext_d, GAP_DIRECTION, gap_t * per_px, 0.30 * per_px)
        else:
            clr_d = dilate(ext_d, gap_t * per_px)
        for layer, img in (("symbol", sym_d), ("symbol_ext", ext_d), ("symbol_ext_clearance", clr_d)):
            placed = place_mask(img, size, DEFAULT_SAFETY_MARGIN)
            layers[layer]["sizes"][str(size)] = save(placed, f"{layer}_{size}.png", written)

    manifest = {
        "format": MANIFEST_FORMAT,
        "format_version": MANIFEST_FORMAT_VERSION,
        "name": "default",
        "description": "Neutrales Standard-Grafikset: Symbol, optionale Erweiterungsebene und Freistellmaske.",
        "safety_margin": DEFAULT_SAFETY_MARGIN,
        "layers": layers,
        "provenance": {
            "tool": "tools/derive_default_graphic_set.py",
            "note": "Nur der Alphakanal der Originale wird verwendet; Originale bleiben unverändert.",
            "sources": {
                "symbol": {"file": "private-original-symbol.png", "sha256": sha256(source_symbol)},
                "symbol_ext": {"file": "private-original-symbol-ext.png", "sha256": sha256(source_ext)},
            },
            "common_alpha_bounds_px": [union.x(), union.y(), union.width(), union.height()],
            "master_size_px": MASTER,
            "master_gap_px": MASTER_GAP,
            "tuned_sizes": {str(k): {"symbol_thickening_px": v[0], "ext_thickening_px": v[1], "gap_px": v[2],
                                     "gap_one_sided": v[3]} for k, v in TUNED.items()},
        },
    }
    (TARGET / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(written)} Masken + manifest.json -> {TARGET}")

    if args.preview:
        write_preview(args.preview)
    return 0


def write_preview(directory: Path) -> None:
    from dynamic_icon_engine import GraphicSet, IconAppearance, IconRenderer

    directory.mkdir(parents=True, exist_ok=True)
    renderer = IconRenderer(GraphicSet.load(TARGET))
    sizes = (16, 20, 24, 32, 48)
    zoom = 8
    looks = [IconAppearance("#103C85", "#FFFFFF"), IconAppearance("#C7CCD2", "#CE2028", True),
             IconAppearance("#36B9F5", "#58EE75"), IconAppearance("#FFDD32", "#202020", True)]
    width = sum(s * zoom + 10 for s in sizes)
    sheet = QImage(width, len(looks) * (48 * zoom + 10), QImage.Format.Format_ARGB32)
    sheet.fill(QColor("#808080"))
    p = QPainter(sheet)
    for row, look in enumerate(looks):
        x = 0
        for s in sizes:
            img = renderer.render_image(look, s)
            p.drawImage(x, row * (48 * zoom + 10), img.scaled(s * zoom, s * zoom))
            x += s * zoom + 10
    p.end()
    sheet.save(str(directory / "derive_preview.png"))


if __name__ == "__main__":
    raise SystemExit(main())
