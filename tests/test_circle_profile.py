from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys

import pytest
from PySide6.QtGui import QColor

from dynamic_icon_engine import CircleProfile, GraphicSet, IconAppearance, IconRenderer, InvalidAppearanceError


APPEARANCE = IconAppearance("#F4C542", "#FFFFFF")


@pytest.mark.parametrize("size", [16, 20, 24, 32])
@pytest.mark.parametrize("border", [None, "#20242a"])
def test_circle_transparency_opacity_and_outline(size, border):
    renderer = IconRenderer(profile=CircleProfile(border, border_width=2))
    full, dimmed, empty = (
        renderer.render_image(APPEARANCE, size, background_opacity=opacity)
        for opacity in (1, .25, 0)
    )
    center = size // 2
    for image in (full, dimmed, empty):
        assert image.pixelColor(0, 0).alpha() == 0
    assert full.pixelColor(center, center) == QColor("#F4C542")
    assert dimmed.pixelColor(center, center).alpha() == 64
    assert empty.pixelColor(center, center).alpha() == 0
    margin = size // 8
    if border:
        assert full.pixelColor(center, margin) == dimmed.pixelColor(center, margin)
        assert empty.pixelColor(center, margin).name() == border
    else:
        assert all(empty.pixelColor(x, y).alpha() == 0 for x in range(size) for y in range(size))


def test_circle_profile_validates_and_loads_no_graphic_set(monkeypatch):
    def unexpected_resource_load():
        pytest.fail("circle profile tried to load a graphic set")

    monkeypatch.setattr(GraphicSet, "load_default", unexpected_resource_load)
    renderer = IconRenderer(profile=CircleProfile())
    assert renderer.graphic_set is None
    with pytest.raises(InvalidAppearanceError, match="symbol_ext"):
        renderer.render_image(IconAppearance("#F4C542", "#FFFFFF", True), 16)
    with pytest.raises(InvalidAppearanceError):
        CircleProfile("red")
    with pytest.raises(ValueError):
        CircleProfile(border_width=0)


def test_icon_requires_gui_thread_even_with_cached_frame(qapp):
    renderer = IconRenderer(profile=CircleProfile())
    renderer.render_icon(APPEARANCE)
    with ThreadPoolExecutor() as executor:
        with pytest.raises(RuntimeError, match="GUI-Thread"):
            executor.submit(renderer.render_icon, APPEARANCE).result()


@pytest.mark.parametrize("core_app", [False, True])
def test_render_image_without_gui_application_and_render_icon_is_guarded(core_app):
    script = """
from PySide6.QtCore import QCoreApplication
from dynamic_icon_engine import CircleProfile, IconAppearance, IconRenderer
{create_app}
appearance = IconAppearance("#F4C542", "#FFFFFF")
for renderer in (IconRenderer(), IconRenderer(profile=CircleProfile())):
    assert not renderer.render_image(appearance, 16).isNull()
    try:
        renderer.render_icon(appearance)
    except RuntimeError as error:
        assert "QGuiApplication" in str(error)
    else:
        raise AssertionError("missing GUI application was accepted")
"""
    result = subprocess.run(
        [sys.executable, "-c", script.format(create_app="app = QCoreApplication([])" if core_app else "")],
        capture_output=True, text=True, timeout=15,
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
    )
    assert result.returncode == 0, result.stderr
