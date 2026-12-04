from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage

from conftest import make_shape
from dynamic_icon_engine import GraphicSet, GraphicSetError, default_graphic_set_location
from dynamic_icon_engine.graphic_set import alpha_bounds, alpha_values, safety_margin_px

DEFAULT_DIR = Path(str(default_graphic_set_location()))


def test_default_set_loads_with_all_layers():
    gs = GraphicSet.load_default()
    assert gs.name == "default"
    assert gs.has_symbol_ext and gs.has_symbol_ext_clearance
    assert gs.source_size == (512, 512)
    assert gs.tuned_sizes() == (16, 20, 24, 32)


def test_default_runtime_resources_are_small_derived_masks():
    files = sorted(p.name for p in DEFAULT_DIR.iterdir() if p.is_file() and p.suffix in (".png", ".json"))
    assert "manifest.json" in files
    total = sum((DEFAULT_DIR / f).stat().st_size for f in files)
    assert total < 100_000  # originals (MB-sized) are not runtime resources
    manifest = json.loads((DEFAULT_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["layers"]) == {"symbol", "symbol_ext", "symbol_ext_clearance"}
    sources = manifest["provenance"]["sources"]
    # Public provenance only names private originals neutrally; no internal
    # workspace or host terminology is shipped (DIE-RV06).
    assert sources["symbol"]["file"] == "private-original-symbol.png"
    assert sources["symbol_ext"]["file"] == "private-original-symbol-ext.png"
    assert "privat" in manifest["provenance"]["note"].lower()
    assert "nicht Teil dieses Pakets" in manifest["provenance"]["note"]


@pytest.mark.parametrize("size", [16, 20, 24, 32, 48, 64, 128, 256])
def test_symbol_is_large_but_keeps_safety_margin(size):
    gs = GraphicSet.load_default()
    margin = safety_margin_px(size, gs.safety_margin)
    for ext in (False, True):
        bounds = alpha_bounds(gs.foreground_mask(size, ext))
        assert bounds is not None
        assert bounds.left() >= margin and bounds.top() >= margin
        assert bounds.right() <= size - 1 - margin and bounds.bottom() <= size - 1 - margin
        # as large as possible: the tall shape spans the full content height
        assert bounds.height() >= size - 2 * margin - 1
    assert margin == (1 if size in (16, 20) else margin)


def test_safety_margin_is_one_pixel_at_16():
    assert safety_margin_px(16, 1 / 16) == 1
    assert safety_margin_px(256, 1 / 16) == 16
    assert safety_margin_px(16, 0) == 0


def _centre_x(bounds: QRect) -> float:
    return bounds.left() + (bounds.width() - 1) / 2


def test_custom_neutral_shape_is_centered_and_layers_stay_aligned():
    # Non-square canvas, shape placed off-centre: the engine must use the common
    # alpha geometry, scale proportionally and centre it.
    symbol = make_shape(300, 200, QRect(40, 20, 60, 120))     # tall rectangle, left part
    ext = make_shape(300, 200, QRect(100, 80, 60, 60), ellipse=True)  # right of the symbol
    gs = GraphicSet(symbol, ext, name="neutral-test")
    assert gs.content_bounds == (40, 20, 120, 120)
    size = 64
    margin = safety_margin_px(size, gs.safety_margin)
    sym = alpha_bounds(gs.layer_mask("symbol", size))
    ext_b = alpha_bounds(gs.layer_mask("symbol_ext", size))
    union = sym.united(ext_b)
    assert union.left() == margin and union.top() == margin
    assert union.right() == size - 1 - margin
    # proportions preserved: symbol 60x120 and ext 60x60 in a 120x120 box
    content = size - 2 * margin
    assert sym.height() == pytest.approx(content, abs=1)
    assert sym.width() == pytest.approx(content / 2, abs=1)
    assert ext_b.width() == pytest.approx(content / 2, abs=1)
    # relative alignment: ext starts where the symbol ends, vertically at 60/120
    assert ext_b.left() - sym.left() == pytest.approx(content / 2, abs=1)
    assert ext_b.top() - sym.top() == pytest.approx(content / 2, abs=1)


def test_single_layer_set_without_extension():
    gs = GraphicSet(make_shape(50, 80, QRect(10, 5, 20, 70), ellipse=True))
    assert not gs.has_symbol_ext
    with pytest.raises(GraphicSetError):
        gs.foreground_mask(16, True)
    mask = gs.foreground_mask(32, False)
    b = alpha_bounds(mask)
    assert abs(_centre_x(b) - 15.5) <= 0.5


def test_clearance_cuts_gap_into_symbol_but_extension_is_visible():
    gs = GraphicSet.load_default()
    for size in (16, 24, 64, 256):
        plain = alpha_values(gs.foreground_mask(size, False))
        with_ext = alpha_values(gs.foreground_mask(size, True))
        ext = alpha_values(gs.layer_mask("symbol_ext", size))
        clearance = alpha_values(gs.layer_mask("symbol_ext_clearance", size))
        # symbol pixels next to the bar (inside the clearance, outside the bar) become gaps
        gap = [i for i in range(size * size) if clearance[i] >= 0xC0 and ext[i] <= 0x10 and plain[i] >= 0xC0]
        assert len(gap) >= size // 3, f"too few gap pixels at {size}px"  # 16-24 px: one-sided gap
        assert all(with_ext[i] <= 0x40 for i in gap)
        # bar pixels are fully drawn
        bar = [i for i in range(size * size) if ext[i] == 255]
        assert len(bar) >= size // 2 and all(with_ext[i] == 255 for i in bar)


def _copy_default(tmp_path: Path) -> Path:
    target = tmp_path / "set"
    shutil.copytree(DEFAULT_DIR, target, ignore=shutil.ignore_patterns("__pycache__", "*.py"))
    return target


def test_load_from_path_and_string(tmp_path):
    target = _copy_default(tmp_path)
    assert GraphicSet.load(target).name == "default"
    assert GraphicSet.load(str(target)).has_symbol_ext


def _edit_manifest(target: Path, change) -> None:
    path = target / "manifest.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize("mutate, message", [
    (lambda t: (t / "manifest.json").unlink(), "Manifest"),
    (lambda t: (t / "manifest.json").write_text("{not json", encoding="utf-8"), "kein gültiges JSON"),
    (lambda t: (t / "manifest.json").write_text("[]", encoding="utf-8"), "JSON-Objekt"),
    (lambda t: _edit_manifest(t, lambda d: d.update(format="other")), "format"),
    (lambda t: _edit_manifest(t, lambda d: d.update(format_version=99)), "format_version"),
    (lambda t: _edit_manifest(t, lambda d: d["layers"].pop("symbol")), "symbol"),
    (lambda t: _edit_manifest(t, lambda d: d["layers"].update(badge={"file": "x.png"})), "unbekannte Ebene"),
    (lambda t: _edit_manifest(t, lambda d: d["layers"]["symbol"].update(file="../evil.png")), "relativer Dateiname"),
    (lambda t: _edit_manifest(t, lambda d: d["layers"]["symbol"].update(file="C:/x.png")), "relativer Dateiname"),
    (lambda t: _edit_manifest(t, lambda d: d["layers"]["symbol"]["sizes"].update({"0": "a.png"})), "ungültige Größe"),
    (lambda t: _edit_manifest(t, lambda d: d.update(safety_margin=0.5)), "safety_margin"),
    (lambda t: (t / "symbol.png").unlink(), "Datei nicht gefunden"),
    (lambda t: (t / "symbol_ext.png").write_bytes(b"\x89PNG broken"), "defekt"),
    (lambda t: (t / "symbol_16.png").unlink(), "Datei nicht gefunden"),
    (lambda t: _edit_manifest(t, lambda d: d["layers"]["symbol"]["sizes"].update({"16": "symbol_20.png"})), "16 px"),
    (lambda t: _edit_manifest(t, lambda d: d["layers"].pop("symbol_ext")), "symbol_ext_clearance"),
])
def test_broken_resources_give_readable_errors(tmp_path, mutate, message):
    target = _copy_default(tmp_path)
    mutate(target)
    with pytest.raises(GraphicSetError) as info:
        GraphicSet.load(target)
    assert message in str(info.value)


def test_missing_directory(tmp_path):
    with pytest.raises(GraphicSetError, match="nicht gefunden"):
        GraphicSet.load(tmp_path / "does-not-exist")


def test_invalid_images_in_constructor():
    with pytest.raises(GraphicSetError, match="leer"):
        GraphicSet(QImage())
    rgb = QImage(10, 10, QImage.Format.Format_RGB32)
    rgb.fill(QColor("#ffffff"))
    with pytest.raises(GraphicSetError, match="Alphakanal"):
        GraphicSet(rgb)
    empty = QImage(10, 10, QImage.Format.Format_ARGB32)
    empty.fill(QColor(0, 0, 0, 0))
    with pytest.raises(GraphicSetError, match="transparent"):
        GraphicSet(empty)
    with pytest.raises(GraphicSetError, match="erwartet"):
        GraphicSet(make_shape(10, 10, QRect(2, 2, 5, 5)), make_shape(12, 10, QRect(2, 2, 5, 5)))
    with pytest.raises(GraphicSetError, match="transparent"):
        GraphicSet(make_shape(10, 10, QRect(2, 2, 5, 5)), empty)
    with pytest.raises(GraphicSetError, match="safety_margin"):
        GraphicSet(make_shape(10, 10, QRect(2, 2, 5, 5)), safety_margin=float("nan"))
    with pytest.raises(GraphicSetError):
        GraphicSet(make_shape(10, 10, QRect(2, 2, 5, 5))).layer_mask("symbol", 0)
