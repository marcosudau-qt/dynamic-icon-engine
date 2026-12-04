"""Regression tests for the reviewed contract deviations DIE-RV02 (A2-A7)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from PySide6.QtCore import QRect

from conftest import make_shape
from dynamic_icon_engine import (
    AnimationRegistry, GraphicSet, GraphicSetError, IconAppearance, IconController,
    IconRenderer, InvalidAnimationError, InvalidAppearanceError, default_graphic_set_location,
)

DEFAULT_DIR = Path(str(default_graphic_set_location()))


def test_identical_set_appearance_after_unregister_is_a_noop(qapp, clock):
    registry = AnimationRegistry()
    controller = IconController(registry=registry, clock=clock)
    appearance = IconAppearance("#103C85", "#FFFFFF", animation="pulse_slow")
    try:
        assert controller.set_appearance(appearance) is True
        assert controller.is_animating and controller._timer.isActive()
        start = controller._start_ms
        registry.unregister("pulse_slow")
        clock.advance(123)
        # Identical normalized appearance: no-op, no registry requirement, the
        # running animation keeps its snapshot.
        assert controller.set_appearance(IconAppearance("#103c85", "#ffffff", animation="pulse_slow")) is False
        assert controller.is_animating and controller._timer.isActive()
        assert controller._start_ms == start
        # A genuinely *changed* appearance still needs a registered animation.
        with pytest.raises(InvalidAppearanceError, match="nicht registriert"):
            controller.set_appearance(IconAppearance("#087A38", "#FFFFFF", animation="pulse_slow"))
    finally:
        controller.dispose()


def _copy_default(tmp_path: Path) -> Path:
    target = tmp_path / "set"
    shutil.copytree(DEFAULT_DIR, target, ignore=shutil.ignore_patterns("__pycache__", "*.py"))
    return target


@pytest.mark.parametrize("bad_key", ["\u00b2", "\u0662", "1.0", "-1", "0", ""])
def test_manifest_rejects_non_ascii_or_non_positive_size_keys(tmp_path, bad_key):
    target = _copy_default(tmp_path)
    manifest_path = target / "manifest.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["layers"]["symbol"]["sizes"][bad_key] = "symbol_16.png"
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(GraphicSetError, match="ungültige Größe"):
        GraphicSet.load(target)


def test_manifest_still_accepts_plain_ascii_decimal_keys(tmp_path):
    target = _copy_default(tmp_path)
    assert GraphicSet.load(target).tuned_sizes() == (16, 20, 24, 32)


@pytest.mark.parametrize("bad", [None, "not-an-image", 42])
def test_graphic_set_symbol_wrong_type_raises_graphic_set_error(bad):
    with pytest.raises(GraphicSetError, match="QImage"):
        GraphicSet(bad)  # type: ignore[arg-type]


@pytest.mark.parametrize("field", ["symbol_ext", "symbol_ext_clearance"])
def test_graphic_set_optional_wrong_type_raises_graphic_set_error(field):
    symbol = make_shape(20, 20, QRect(5, 2, 10, 16))
    kwargs = {"symbol_ext": symbol}
    if field == "symbol_ext_clearance":
        kwargs["symbol_ext_clearance"] = symbol
    kwargs[field] = "not-an-image"
    with pytest.raises(GraphicSetError, match="QImage"):
        GraphicSet(symbol, **kwargs)  # type: ignore[arg-type]


def test_registry_contains_returns_false_for_unhashable_and_foreign_values():
    registry = AnimationRegistry()
    assert ("pulse_slow" in registry) is True
    assert ("none" in registry) is True
    assert ([1] in registry) is False
    assert ({"x": 1} in registry) is False
    assert (None in registry) is False
    with pytest.raises(InvalidAnimationError):
        registry.get([1])  # type: ignore[arg-type]


def test_renderer_rejects_bool_cache_limit():
    with pytest.raises(ValueError, match="bool"):
        IconRenderer(max_cached_icons=True)  # type: ignore[arg-type]
    assert IconRenderer(max_cached_icons=0).max_cached_icons == 0
