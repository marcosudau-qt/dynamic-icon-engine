"""Render icons to PNG files without any Qt application (no window, no display).

``IconRenderer.render_image()`` works with QImage only and needs no
QGuiApplication - useful for build scripts, previews or automated checks.
(``render_icon()`` and ``IconController`` do need a QGuiApplication.)
Run:  python examples/headless_render.py OUTPUT_DIR
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dynamic_icon_engine import CircleProfile, IconAppearance, IconRenderer

SIZES = (16, 32, 64)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output_dir", type=Path, help="Zielverzeichnis für die PNG-Dateien")
    args = parser.parse_args(argv)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    jobs = (
        ("square", IconRenderer(), IconAppearance("#103C85", "#FFFFFF")),
        ("square_ext", IconRenderer(), IconAppearance("#C7CCD2", "#CE2028", symbol_ext=True)),
        ("circle", IconRenderer(profile=CircleProfile("#20242A")), IconAppearance("#F4C542", "#FFFFFF")),
    )
    for name, renderer, appearance in jobs:
        for size in SIZES:
            for opacity in (1.0, 0.4):
                image = renderer.render_image(appearance, size, background_opacity=opacity)
                target = args.output_dir / f"{name}_{size}px_{int(opacity * 100)}.png"
                if not image.save(str(target)):
                    raise OSError(f"Konnte {target} nicht schreiben")
                print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
