"""Own graphic set: alpha masks from QImages and from a directory with manifest.json.

1. ``GraphicSet(symbol, symbol_ext, symbol_ext_clearance, name=...)`` directly from QImages.
2. The same masks written as PNG files plus ``manifest.json`` and loaded with
   ``GraphicSet.load(directory)`` - the format a host ships with its application.
The window compares the symbol without and with extension layer (``symbol_ext``);
the clearance mask leaves a gap between ring and bar.
Run:  python examples/custom_graphic_set.py  [--export DIR] [--quit-after-ms N] [--screenshot FILE.png]
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QSize, QTimer
from PySide6.QtWidgets import QApplication, QGridLayout, QLabel, QWidget

from demo_graphics import create_demo_graphic_set, write_demo_graphic_set
from dynamic_icon_engine import GraphicSet, GraphicSetError, IconAppearance, IconController, IconRenderer

SIZES = (16, 20, 24, 32, 64)
LOOKS = (
    ("symbol_ext=False", IconAppearance("#2B4C7E", "#FFFFFF")),
    ("symbol_ext=True", IconAppearance("#2B4C7E", "#FFFFFF", symbol_ext=True)),
    ("symbol_ext=True, helle Farbe", IconAppearance("#E8ECEF", "#B3261E", symbol_ext=True)),
)


def load_from_directory(export_dir: Path | None) -> GraphicSet:
    """Write the demo set as files and load it again via its manifest."""
    if export_dir is not None:
        return GraphicSet.load(write_demo_graphic_set(export_dir))
    with tempfile.TemporaryDirectory() as tmp:
        # GraphicSet.load reads everything at once; the directory may vanish afterwards.
        return GraphicSet.load(write_demo_graphic_set(tmp))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--export", type=Path, help="schreibt das Grafikset (PNG + manifest.json) hierhin")
    parser.add_argument("--quit-after-ms", type=int, default=0, help="beendet nach N ms (0 = nie)")
    parser.add_argument("--screenshot", type=Path, help="speichert das Fenster vor dem Beenden als PNG")
    args = parser.parse_args(argv)

    app = QApplication(sys.argv[:1])
    direct = create_demo_graphic_set()
    loaded = load_from_directory(args.export)
    print(f"direkt: name={direct.name} ext={direct.has_symbol_ext} "
          f"clearance={direct.has_symbol_ext_clearance} source_size={direct.source_size}")
    print(f"geladen: name={loaded.name} content_bounds={loaded.content_bounds} "
          f"safety_margin={loaded.safety_margin}")

    # A broken set is reported with a readable GraphicSetError, never silently replaced.
    try:
        GraphicSet.load(Path(tempfile.gettempdir()) / "does-not-exist-dynamic-icon-engine")
    except GraphicSetError as exc:
        print("erwarteter Fehler:", exc)

    renderer = IconRenderer(loaded)
    window = QWidget()
    window.setWindowTitle("Eigenes Grafikset")
    window.setStyleSheet("background: #F3F3F3; color: #202020; font-family: 'Segoe UI', Arial, sans-serif;")
    grid = QGridLayout(window)
    grid.setHorizontalSpacing(14)
    for column, size in enumerate(SIZES, start=1):
        grid.addWidget(QLabel(f"{size} px"), 0, column)
    for row, (label, appearance) in enumerate(LOOKS, start=1):
        grid.addWidget(QLabel(label), row, 0)
        icon = renderer.render_icon(appearance)
        for column, size in enumerate(SIZES, start=1):
            cell = QLabel()
            cell.setPixmap(icon.pixmap(QSize(size, size), 1.0))
            grid.addWidget(cell, row, column)

    # The same set drives a controller, e.g. for the window icon.
    controller = IconController(renderer=renderer, parent=window)
    controller.iconChanged.connect(window.setWindowIcon)
    controller.set_appearance(IconAppearance("#2B4C7E", "#FFFFFF", animation="pulse_slow"))
    app.aboutToQuit.connect(controller.dispose)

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
