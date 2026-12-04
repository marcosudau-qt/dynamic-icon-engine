"""Entry point of the test lab.

Options:
  --color-scheme {system,light,dark}  default: follow the system colour scheme
  --smoke                             run through all reference cases, then quit (exit code 0 = ok)
  --screenshot DIR                    with --smoke: save window screenshots into DIR
  --duration-ms N                     with --smoke: dwell time per step (default 250)
"""

from __future__ import annotations

import argparse
import sys
import traceback
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="dynamic-icon-testlab", description="Dynamic Icon Engine – Testlabor")
    parser.add_argument("--color-scheme", choices=("system", "light", "dark"), default="system")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--screenshot", type=Path)
    parser.add_argument("--duration-ms", type=int, default=250)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse(sys.argv[1:] if argv is None else argv)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    if args.color_scheme != "system":
        scheme = Qt.ColorScheme.Light if args.color_scheme == "light" else Qt.ColorScheme.Dark
        app.styleHints().setColorScheme(scheme)

    from .palette import TEST_CASES
    from .window import TestLabWindow

    window = TestLabWindow()
    window.resize(1180, 760)
    window.show()
    if not args.smoke:
        return app.exec()

    failures: list[str] = []
    steps = list(range(len(TEST_CASES)))
    shot_dir = args.screenshot
    if shot_dir:
        shot_dir.mkdir(parents=True, exist_ok=True)

    def step() -> None:
        try:
            if steps:
                index = steps.pop(0)
                window.apply_case(index)
                if window.controller.appearance != TEST_CASES[index].appearance():
                    failures.append(f"Testfall {TEST_CASES[index].name} nicht übernommen")
                if shot_dir and index in (0, 3, 12):
                    window.grab().save(str(shot_dir / f"testlab_{args.color_scheme}_case{index:02d}.png"))
                QTimer.singleShot(args.duration_ms, step)
                return
            window.apply_custom_definition()
            if not window.controller.is_animating:
                failures.append("custom-Animation läuft nicht")
            if shot_dir:
                window.tabs.setCurrentIndex(1)
                app.processEvents()
                window.grab().save(str(shot_dir / f"testlab_{args.color_scheme}_vergleich.png"))
            window.close()
            if window.controller.is_animating or not window.controller.is_disposed:
                failures.append("Controller nach Schließen nicht sauber beendet")
            app.quit()
        except Exception:  # pragma: no cover - smoke diagnostics
            failures.append(traceback.format_exc())
            app.quit()

    QTimer.singleShot(200, step)
    app.exec()
    for failure in failures:
        print("SMOKE-FEHLER:", failure, file=sys.stderr)
    print(f"testlab smoke: {'OK' if not failures else 'FEHLER'} ({len(TEST_CASES)} Testfälle)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
