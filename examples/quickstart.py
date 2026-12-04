"""Quick start: one controller drives the window icon and (if available) a tray icon.

The host owns QApplication, the window and the tray icon; the engine only
delivers icons. Run:  python examples/quickstart.py
Automatic end after N ms (e.g. for a smoke run):  --quit-after-ms 1500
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

    app = QApplication(sys.argv[:1])                     # 1. the host creates the application
    window = QLabel("Das Fenster- und Tray-Icon kommt von der Dynamic Icon Engine.")
    window.resize(460, 80)

    controller = IconController(parent=window)           # 2. in the GUI thread, after QApplication
    controller.iconChanged.connect(window.setWindowIcon)  # 3. connect the icon to its consumers
    tray = QSystemTrayIcon(window)
    controller.iconChanged.connect(tray.setIcon)

    # 4. describe only the look: background, symbol colour, optional animation
    controller.set_appearance(IconAppearance("#103C85", "#FFFFFF", animation="pulse_slow"))

    if QSystemTrayIcon.isSystemTrayAvailable():
        tray.show()
    app.aboutToQuit.connect(controller.dispose)          # 5. no timer, no signal after the end
    window.show()
    if args.quit_after_ms > 0:
        QTimer.singleShot(args.quit_after_ms, app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
