"""Finite animation: blink a fixed number of times, then stay opaque.

Shows animationFinished, replay() and that setting the identical look again
does not restart a finished animation.
Run:  python examples/finite_animation.py  [--quit-after-ms N]
"""

from __future__ import annotations

import argparse
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from dynamic_icon_engine import AnimationDefinition, AnimationRegistry, IconAppearance, IconController

# Two hard on/off flashes of 500 ms each (250 ms at 100 %, 250 ms at 30 %), then opaque.
FLASH_TWICE = AnimationDefinition(min_opacity=0.3, max_opacity=1.0, period_ms=500,
                                  transition="step", repetitions=2)
LOOK = IconAppearance("#087A38", "#FFFFFF", animation="flash_twice")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quit-after-ms", type=int, default=0, help="beendet nach N ms (0 = nie)")
    args = parser.parse_args(argv)

    app = QApplication(sys.argv[:1])
    window = QWidget()
    window.setWindowTitle("Endliche Animation")

    registry = AnimationRegistry({"flash_twice": FLASH_TWICE})
    controller = IconController(registry=registry, parent=window)

    preview = QLabel()
    log = QLabel()
    controller.iconChanged.connect(lambda icon: preview.setPixmap(icon.pixmap(64, 64)))
    controller.iconChanged.connect(window.setWindowIcon)

    def finished() -> None:
        # After repetitions * period_ms the background is fully opaque (1.0) and the timer stops.
        print(f"animationFinished: is_animating={controller.is_animating} "
              f"background_opacity={controller.background_opacity}")
        log.setText("Animation beendet – Hintergrund wieder voll deckend.")

    controller.animationFinished.connect(finished)

    def set_same_look_again() -> None:
        changed = controller.set_appearance(LOOK)       # identical -> False, nothing restarts
        log.setText(f"set_appearance(gleiches Aussehen) -> {changed}")

    def replay() -> None:
        log.setText(f"replay() -> {controller.replay()}")  # deliberately re-trigger

    def preset() -> None:
        controller.set_appearance(IconAppearance("#103C85", "#FFFFFF", animation="blink_triple"))
        log.setText("Preset blink_triple läuft (3 × 400 ms).")

    buttons = QHBoxLayout()
    for label, slot in (("Gleiches Aussehen erneut setzen", set_same_look_again),
                        ("replay()", replay), ("Preset blink_triple", preset)):
        button = QPushButton(label)
        button.clicked.connect(slot)
        buttons.addWidget(button)

    layout = QVBoxLayout(window)
    layout.addWidget(preview)
    layout.addWidget(log)
    layout.addLayout(buttons)

    controller.set_appearance(LOOK)
    app.aboutToQuit.connect(controller.dispose)
    window.show()
    if args.quit_after_ms > 0:
        QTimer.singleShot(args.quit_after_ms, app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
