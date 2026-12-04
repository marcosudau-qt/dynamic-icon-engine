"""Static icon without controller and timer: IconRenderer.render_icon() -> QIcon.

Suitable when the look changes rarely and no animation is needed (window icon,
button, list entry). Run:  python examples/static_icon.py  [--quit-after-ms N]
"""

from __future__ import annotations

import argparse
import sys

from PySide6.QtCore import QSize, QTimer
from PySide6.QtWidgets import QApplication, QGridLayout, QLabel, QWidget

from dynamic_icon_engine import IconAppearance, IconRenderer

LOOKS = {
    "Standard": IconAppearance("#103C85", "#FFFFFF"),
    "Mit Erweiterung": IconAppearance("#C7CCD2", "#CE2028", symbol_ext=True),
    "Kleinbuchstaben werden normalisiert": IconAppearance("#087a38", "#ffffff"),
}
SIZES = (16, 24, 32, 64)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quit-after-ms", type=int, default=0, help="beendet nach N ms (0 = nie)")
    args = parser.parse_args(argv)

    app = QApplication(sys.argv[:1])
    renderer = IconRenderer()                           # bundled default graphic set, all default sizes

    window = QWidget()
    window.setWindowTitle("Statisches Icon")
    grid = QGridLayout(window)
    for column, size in enumerate(SIZES, start=1):
        grid.addWidget(QLabel(f"{size} px"), 0, column)
    for row, (label, appearance) in enumerate(LOOKS.items(), start=1):
        icon = renderer.render_icon(appearance)          # one pixmap per size, cached
        grid.addWidget(QLabel(label), row, 0)
        for column, size in enumerate(SIZES, start=1):
            cell = QLabel()
            # Device pixel ratio 1.0 -> a pixmap of exactly `size` x `size` pixels, also on HiDPI
            # screens (without it Qt picks a larger pixmap there, see docs/user-guide/integration.md).
            cell.setPixmap(icon.pixmap(QSize(size, size), 1.0))
            grid.addWidget(cell, row, column)

    window.setWindowIcon(renderer.render_icon(LOOKS["Standard"]))
    print("validate():", renderer.validate(LOOKS["Kleinbuchstaben werden normalisiert"]))
    window.show()
    if args.quit_after_ms > 0:
        QTimer.singleShot(args.quit_after_ms, app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
