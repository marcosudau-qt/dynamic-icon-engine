"""Integration example: drive an existing QSystemTrayIcon and a window icon, with a clean shutdown.

Not part of the engine core. The host owns QApplication, the window and the tray
icon; the engine only delivers icons. Every 4 s the example switches to the next
look (static, endless pulse, finite blink, extension layer).
Run:  python examples/tray_example.py  [--quit-after-ms N]
"""

from __future__ import annotations

import argparse
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QLabel, QSystemTrayIcon

from dynamic_icon_engine import IconAppearance, IconController


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quit-after-ms", type=int, default=0, help="beendet nach N ms (0 = nie)")
    args = parser.parse_args(argv)

    app = QApplication(sys.argv[:1])
    window = QLabel("Beispiel-Host: Tray- und Fenstericon werden von der Engine geliefert.")
    window.resize(460, 80)

    controller = IconController(parent=window)           # GUI thread, after QApplication
    tray = QSystemTrayIcon(window)                       # the host owns the tray icon
    tray.setToolTip("Dynamic Icon Engine – Beispiel")
    controller.iconChanged.connect(tray.setIcon)         # dynamic: every frame
    controller.iconChanged.connect(window.setWindowIcon)  # window icon: best effort on Windows

    looks = [
        IconAppearance("#103C85", "#FFFFFF"),
        IconAppearance("#FFDD32", "#202020", animation="pulse_slow"),
        IconAppearance("#087A38", "#FFFFFF", animation="blink_triple"),
        IconAppearance("#C7CCD2", "#CE2028", symbol_ext=True),
    ]
    controller.set_appearance(looks[0])
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray.show()
    else:
        window.setText(window.text() + "\n(Kein System-Tray verfügbar – nur Fenstericon.)")

    index = 0

    def next_look() -> None:
        nonlocal index
        index = (index + 1) % len(looks)
        controller.set_appearance(looks[index])

    switcher = QTimer(window, interval=4000, timeout=next_look)
    switcher.start()

    def shutdown() -> None:
        switcher.stop()
        controller.dispose()  # no timer, no late signal afterwards
        tray.hide()

    app.aboutToQuit.connect(shutdown)
    window.show()
    if args.quit_after_ms > 0:
        QTimer.singleShot(args.quit_after_ms, app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
