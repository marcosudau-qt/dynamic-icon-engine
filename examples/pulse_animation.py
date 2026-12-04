"""Endless pulse: generic preset, own animation definition and stop_animation().

Only the background opacity is animated; the symbol stays fully opaque.
Run:  python examples/pulse_animation.py  [--quit-after-ms N]
"""

from __future__ import annotations

import argparse
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from dynamic_icon_engine import AnimationDefinition, AnimationRegistry, IconAppearance, IconController

# Own definition: smooth pulse between 100 % and 35 % background opacity,
# 2 s per cycle, the first 300 ms of each cycle held at 100 %. Endless (repetitions=None).
BREATHE = AnimationDefinition(min_opacity=0.35, max_opacity=1.0, period_ms=2000,
                              transition="smooth", repetitions=None, hold_max_ms=300)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quit-after-ms", type=int, default=0, help="beendet nach N ms (0 = nie)")
    args = parser.parse_args(argv)

    app = QApplication(sys.argv[:1])
    window = QWidget()
    window.setWindowTitle("Puls-Animation")

    registry = AnimationRegistry()                      # contains pulse_slow, blink_fast, blink_triple
    registry.register("breathe", BREATHE)               # names: 1-64 chars A-Z a-z 0-9 _ . -
    controller = IconController(registry=registry, parent=window)

    preview = QLabel()
    status = QLabel()

    def show_icon(icon) -> None:
        preview.setPixmap(icon.pixmap(64, 64))
        window.setWindowIcon(icon)
        status.setText(f"Hintergrunddeckkraft: {controller.background_opacity:.2f}   "
                       f"animiert: {controller.is_animating}")

    controller.iconChanged.connect(show_icon)

    buttons = QHBoxLayout()
    for label, appearance in (
        ("Preset pulse_slow", IconAppearance("#FFDD32", "#202020", animation="pulse_slow")),
        ("Eigene Definition breathe", IconAppearance("#103C85", "#FFFFFF", animation="breathe")),
        ("Statisch (none)", IconAppearance("#103C85", "#FFFFFF")),
    ):
        button = QPushButton(label)
        button.clicked.connect(lambda _=False, a=appearance: controller.set_appearance(a))
        buttons.addWidget(button)
    stop = QPushButton("stop_animation()")
    stop.clicked.connect(controller.stop_animation)     # keeps the look, background back to 100 %
    buttons.addWidget(stop)

    layout = QVBoxLayout(window)
    layout.addWidget(preview)
    layout.addWidget(status)
    layout.addLayout(buttons)

    controller.set_appearance(IconAppearance("#FFDD32", "#202020", animation="pulse_slow"))
    app.aboutToQuit.connect(controller.dispose)
    window.show()
    if args.quit_after_ms > 0:
        def finish() -> None:
            print(f"is_animating={controller.is_animating} "
                  f"background_opacity={controller.background_opacity:.2f}")
            app.quit()
        QTimer.singleShot(args.quit_after_ms, finish)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
