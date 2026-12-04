"""Classic square vs. CircleProfile, at several sizes and background opacities.

The square row uses the neutral demo graphic set from demo_graphics.py. The
circle profile draws only a coloured disk (optionally with a fixed outline) on a
transparent surrounding and needs no graphic set.
Run:  python examples/circle_profile.py  [--quit-after-ms N] [--screenshot FILE.png]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import QSize, QTimer
from PySide6.QtWidgets import QApplication, QGridLayout, QLabel, QWidget

from demo_graphics import create_demo_graphic_set
from dynamic_icon_engine import CircleProfile, IconAppearance, IconRenderer

SIZES = (16, 20, 24, 32, 64)
OPACITIES = (1.0, 0.6, 0.2)
LOOK = IconAppearance("#F4C542", "#202020")   # symbol_color is validated but not drawn by the circle


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quit-after-ms", type=int, default=0, help="beendet nach N ms (0 = nie)")
    parser.add_argument("--screenshot", type=Path, help="speichert das Fenster vor dem Beenden als PNG")
    args = parser.parse_args(argv)

    app = QApplication(sys.argv[:1])
    rows = (
        ("Quadrat + eigenes Grafikset", IconRenderer(create_demo_graphic_set())),
        ("CircleProfile()", IconRenderer(profile=CircleProfile())),
        ('CircleProfile("#20242A")', IconRenderer(profile=CircleProfile("#20242A"))),
        ('CircleProfile("#20242A", 2)', IconRenderer(profile=CircleProfile("#20242A", border_width=2))),
    )

    window = QWidget()
    window.setWindowTitle("Kreisprofil und klassisches Quadrat")
    window.setStyleSheet("background: #F3F3F3; color: #202020; font-family: 'Segoe UI', Arial, sans-serif;")
    grid = QGridLayout(window)
    grid.setHorizontalSpacing(14)
    column = 1
    for opacity in OPACITIES:
        for size in SIZES:
            grid.addWidget(QLabel(f"{size} px\n{int(opacity * 100)} %"), 0, column)
            column += 1
    for row, (label, renderer) in enumerate(rows, start=1):
        grid.addWidget(QLabel(label), row, 0)
        column = 1
        for opacity in OPACITIES:
            # background_opacity is what the controller animates; here it is set by hand.
            icon = renderer.render_icon(LOOK, background_opacity=opacity)
            for size in SIZES:
                cell = QLabel()
                cell.setPixmap(icon.pixmap(QSize(size, size), 1.0))
                grid.addWidget(cell, row, column)
                column += 1

    window.setWindowIcon(rows[1][1].render_icon(LOOK))
    window.show()
    if args.quit_after_ms > 0:
        def finish() -> None:
            if args.screenshot:
                args.screenshot.parent.mkdir(parents=True, exist_ok=True)
                print("screenshot:", window.grab().save(str(args.screenshot)), args.screenshot)
            app.quit()
        QTimer.singleShot(args.quit_after_ms, finish)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
