"""Integrity of the bundled default graphic set and its public metadata.

These tests only use public files of the candidate. They do not compare against
the private BASELINE hashes and never touch the original graphics.
"""

from __future__ import annotations

import json
import os
import re
import tomllib
from pathlib import Path, PurePosixPath

import pytest
from PySide6.QtGui import QImage

import dynamic_icon_engine
from dynamic_icon_engine.graphic_set import (
    DEFAULT_SAFETY_MARGIN,
    LAYERS,
    MANIFEST_FORMAT,
    MANIFEST_FORMAT_VERSION,
    alpha_values,
    default_graphic_set_location,
)

RESOURCE_DIR = Path(str(default_graphic_set_location()))
MASTER_SIZE = 512
TUNED_SIZES = (16, 20, 24, 32)


def repo_root() -> Path:
    override = os.environ.get("DIE_REPO_ROOT")
    return Path(override).resolve() if override else Path(__file__).resolve().parents[1]


def read_manifest() -> dict:
    return json.loads((RESOURCE_DIR / "manifest.json").read_text(encoding="utf-8"))


def referenced_files(manifest: dict) -> set[str]:
    names: set[str] = set()
    for spec in manifest["layers"].values():
        names.add(spec["file"])
        names.update(spec.get("sizes", {}).values())
    return names


def test_manifest_lists_exactly_the_bundled_png_files():
    manifest = read_manifest()
    on_disk = {p.name for p in RESOURCE_DIR.iterdir() if p.is_file() and p.suffix == ".png"}
    assert referenced_files(manifest) == on_disk
    assert (RESOURCE_DIR / "manifest.json").is_file()
    assert not [p for p in RESOURCE_DIR.iterdir() if p.is_dir()]


def test_manifest_structure_matches_engine_constants():
    manifest = read_manifest()
    assert manifest["format"] == MANIFEST_FORMAT
    assert manifest["format_version"] == MANIFEST_FORMAT_VERSION
    assert manifest["name"] == "default"
    assert manifest["safety_margin"] == DEFAULT_SAFETY_MARGIN
    assert set(manifest["layers"]) == set(LAYERS)
    for layer in LAYERS:
        spec = manifest["layers"][layer]
        assert set(spec["sizes"]) == {str(size) for size in TUNED_SIZES}


@pytest.mark.parametrize("size", TUNED_SIZES)
def test_tuned_masks_have_the_requested_pixel_size(size):
    manifest = read_manifest()
    for layer in LAYERS:
        image = QImage(str(RESOURCE_DIR / manifest["layers"][layer]["sizes"][str(size)]))
        assert not image.isNull()
        assert image.hasAlphaChannel()
        assert (image.width(), image.height()) == (size, size)
        assert any(alpha_values(image))


@pytest.mark.parametrize("layer", LAYERS)
def test_master_masks_are_512_px_alpha_masks(layer):
    manifest = read_manifest()
    image = QImage(str(RESOURCE_DIR / manifest["layers"][layer]["file"]))
    assert not image.isNull()
    assert image.hasAlphaChannel()
    assert (image.width(), image.height()) == (MASTER_SIZE, MASTER_SIZE)
    assert any(alpha_values(image))


def test_provenance_paths_are_relative_and_contain_no_absolute_paths():
    manifest = read_manifest()
    for label, source in manifest["provenance"]["sources"].items():
        path = PurePosixPath(source["file"])
        assert not path.is_absolute(), (label, source["file"])
        assert ":" not in source["file"], (label, source["file"])
        assert ".." not in path.parts, (label, source["file"])
        assert re.fullmatch(r"[0-9a-f]{64}", source["sha256"]), (label, source["sha256"])


def test_embedded_version_matches_pyproject_metadata():
    root = repo_root()
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["name"] == "dynamic-icon-engine"
    if "version" in project.get("dynamic", []):
        assert "version" not in project
        source = (root / "src/dynamic_icon_engine/_version.py").read_text(encoding="utf-8")
        embedded = re.search(r'''__version__\s*=\s*["']([^"']+)["']''', source)
        assert embedded is not None and embedded.group(1) == dynamic_icon_engine.__version__
    else:
        assert project["version"] == dynamic_icon_engine.__version__
