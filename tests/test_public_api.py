"""The documented public API stays complete, importable and free of duplicates."""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

import dynamic_icon_engine

#: Minimum public surface promised by README.md / the package docstring.
EXPECTED_API = {
    "__version__",
    "ANIMATION_NONE",
    "DEFAULT_SIZES",
    "GENERIC_PRESETS",
    "LAYER_SYMBOL",
    "LAYER_SYMBOL_EXT",
    "LAYER_SYMBOL_EXT_CLEARANCE",
    "TRANSITION_SMOOTH",
    "TRANSITION_STEP",
    "AnimationDefinition",
    "AnimationRegistry",
    "AnimationSample",
    "CircleProfile",
    "DynamicIconEngineError",
    "GraphicSet",
    "GraphicSetError",
    "IconAppearance",
    "IconController",
    "IconRenderer",
    "InvalidAnimationError",
    "InvalidAppearanceError",
    "default_graphic_set_location",
    "next_update_delay_ms",
    "normalize_hex_color",
    "opacity_to_alpha",
    "sample_animation",
    "total_duration_ms",
    "validate_animation_definition",
}


def test_all_is_unique_and_well_formed():
    names = dynamic_icon_engine.__all__
    assert len(names) == len(set(names))
    assert all(isinstance(name, str) and name for name in names)
    assert all(name == "__version__" or not name.startswith("_") for name in names)


def test_every_exported_name_exists():
    missing = [name for name in dynamic_icon_engine.__all__ if not hasattr(dynamic_icon_engine, name)]
    assert missing == []


def test_star_import_matches_all():
    namespace: dict[str, object] = {}
    exec("from dynamic_icon_engine import *", namespace)  # noqa: S102 - deliberate API check
    exported = set(dynamic_icon_engine.__all__)
    assert exported <= set(namespace)
    assert not {name for name in namespace if name.startswith("_")} - {"__builtins__", "__version__"}


def test_promised_public_surface_is_present():
    assert EXPECTED_API <= set(dynamic_icon_engine.__all__)


@pytest.mark.parametrize("module", ["dynamic_icon_engine", "dynamic_icon_engine.testlab"])
def test_public_modules_import(module):
    assert importlib.import_module(module) is not None


def test_import_in_fresh_interpreter_creates_no_qapplication():
    # Importing the engine must not create a QApplication; the host owns that.
    # A fresh interpreter avoids the session-scoped qapp fixture of other tests.
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1"}
    env["PYTHONPATH"] = str(Path(dynamic_icon_engine.__file__).resolve().parent.parent)
    code = (
        "import dynamic_icon_engine;"
        "from PySide6.QtWidgets import QApplication;"
        "raise SystemExit(0 if QApplication.instance() is None else 1)"
    )
    result = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=120)
    assert result.returncode == 0, result.stderr
