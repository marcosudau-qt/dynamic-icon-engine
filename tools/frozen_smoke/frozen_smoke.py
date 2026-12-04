"""Frozen smoke test: proves that the engine and its resources work inside a PyInstaller build.

Build in a venv where the wheel and PyInstaller are installed (``--paths src`` is not
enough: ``--collect-data`` needs the installed package):
    <venv>\\Scripts\\pip install dist\\dynamic_icon_engine-0.2.1-py3-none-any.whl pyinstaller
    <venv>\\Scripts\\pyinstaller --noconfirm --onedir --console --name die_frozen_smoke ^
        --collect-data dynamic_icon_engine ^
        --distpath <out>\\dist --workpath <out>\\build --specpath <out> tools\\frozen_smoke\\frozen_smoke.py
Run: <out>\\dist\\die_frozen_smoke\\die_frozen_smoke.exe  -> exit code 0 and "FROZEN-SMOKE OK"
"""

from __future__ import annotations

import sys

from PySide6.QtCore import QSize
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from dynamic_icon_engine import (
    CircleProfile, GraphicSet, IconAppearance, IconController, IconRenderer, default_graphic_set_location,
)


def main() -> int:
    app = QApplication(sys.argv[:1])  # noqa: F841
    print("frozen:", getattr(sys, "frozen", False))
    print("resources:", default_graphic_set_location())
    graphic_set = GraphicSet.load_default()
    assert graphic_set.has_symbol_ext and graphic_set.tuned_sizes() == (16, 20, 24, 32)
    controller = IconController(graphic_set)
    frames = []
    controller.iconChanged.connect(frames.append)
    controller.set_appearance(IconAppearance("#103C85", "#FFFFFF", animation="blink_triple"))
    circle = IconController(renderer=IconRenderer(sizes=(16, 20, 24), profile=CircleProfile("#20242A")))
    circle_frames = []
    circle.iconChanged.connect(circle_frames.append)
    circle.set_appearance(IconAppearance("#F4C542", "#FFFFFF", animation="blink_triple"))
    QTest.qWait(1500)
    sizes = sorted(s.width() for s in controller.icon().availableSizes())
    ok = (not controller.is_animating) and len(frames) == 7 and sizes == [16, 20, 24, 32, 48, 64, 128, 256]
    controller.dispose()
    circle_images = [icon.pixmap(QSize(16, 16), 1.0).toImage() for icon in circle_frames]
    circle_alphas = [image.pixelColor(8, 8).alpha() for image in circle_images]
    ok = (ok and circle_alphas == [255, 64, 255, 64, 255, 64, 255] and not circle.is_animating
          and all(image.pixelColor(0, 0).alpha() == 0 for image in circle_images))
    circle.dispose()
    print("frames:", len(frames), "sizes:", sizes)
    print("circle alphas:", circle_alphas)
    print("FROZEN-SMOKE OK" if ok else "FROZEN-SMOKE FEHLER")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
