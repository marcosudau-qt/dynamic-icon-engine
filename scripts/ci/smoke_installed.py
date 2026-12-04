"""Smoke test of an *installed* dynamic-icon-engine (wheel in a fresh venv).

Run it with the venv's interpreter from a working directory outside the source tree:

    <venv>/python <checkout>/scripts/ci/smoke_installed.py --source-root <checkout> \
        [--expect-version X.Y.Z]

Checks (offscreen Qt, no tray, no audio, no network):
  * the package is imported from the venv's site-packages, not from the checkout
  * distribution metadata version == ``__version__`` (== ``--expect-version``)
  * console entry point ``dynamic-icon-testlab`` is registered
  * all graphic-set resources named in the installed manifest exist and load
  * rendering at every default size, circle profile, controller run with the real timer
  * testlab GUI smoke via ``python -m dynamic_icon_engine.testlab --smoke`` and via the
    installed console script
Exit code 0 = OK.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import sysconfig
from importlib import metadata
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The Windows console default (cp1252/cp850) cannot print every decoded test-lab
# character; the smoke itself is UTF-8 and must not fail on console encoding.
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

DISTRIBUTION = "dynamic-icon-engine"


def fail(message: str) -> None:
    print(f"[FEHLER] {message}")
    raise SystemExit(1)


def ok(message: str) -> None:
    print(f"[OK] {message}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source-root", type=Path, required=True, help="checkout that must NOT be imported")
    parser.add_argument("--expect-version")
    parser.add_argument("--testlab-duration-ms", type=int, default=40)
    args = parser.parse_args(argv)

    source_root = args.source_root.resolve()
    if Path.cwd().resolve().is_relative_to(source_root):
        fail(f"Arbeitsverzeichnis {Path.cwd()} liegt im Quellbaum {source_root}")

    import dynamic_icon_engine as die

    package_file = Path(die.__file__).resolve()
    purelib = Path(sysconfig.get_paths()["purelib"]).resolve()
    if package_file.is_relative_to(source_root) or not package_file.is_relative_to(purelib):
        fail(f"Paket aus {package_file} importiert, erwartet unter {purelib}")
    ok(f"Import aus site-packages: {package_file}")

    installed = metadata.version(DISTRIBUTION)
    if installed != die.__version__ or (args.expect_version and installed != args.expect_version):
        fail(f"Version: Metadaten {installed!r}, __version__ {die.__version__!r}, erwartet {args.expect_version!r}")
    ok(f"Version {installed}")
    scripts = {ep.name: ep.value for ep in metadata.entry_points(group="console_scripts")}
    if scripts.get("dynamic-icon-testlab") != "dynamic_icon_engine.testlab.__main__:main":
        fail(f"Entry point dynamic-icon-testlab fehlt/falsch: {scripts.get('dynamic-icon-testlab')!r}")
    ok("Entry point dynamic-icon-testlab registriert")

    from PySide6.QtCore import QSize
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv[:1])
    location = die.default_graphic_set_location()
    manifest = json.loads(location.joinpath("manifest.json").read_text(encoding="utf-8"))
    files = {spec["file"] for spec in manifest["layers"].values()}
    files |= {f for spec in manifest["layers"].values() for f in spec.get("sizes", {}).values()}
    missing = sorted(f for f in files if not location.joinpath(f).is_file())
    if missing:
        fail(f"Installierte Masken fehlen: {missing}")
    ok(f"{len(files)} installierte Masken laut Manifest vorhanden")

    graphic_set = die.GraphicSet.load_default()
    if not (graphic_set.has_symbol_ext and graphic_set.has_symbol_ext_clearance
            and graphic_set.tuned_sizes() == (16, 20, 24, 32)):
        fail("Standard-Grafikset unvollständig")
    renderer = die.IconRenderer(graphic_set)
    appearance = die.IconAppearance("#103C85", "#FFFFFF", True)
    for size in die.DEFAULT_SIZES:
        image = renderer.render_image(appearance, size)
        if (image.width(), image.height()) != (size, size) or image.pixelColor(0, 0).alpha() != 255:
            fail(f"Rendering {size} px fehlerhaft")
    icon = renderer.render_icon(appearance)
    if sorted(s.width() for s in icon.availableSizes()) != list(die.DEFAULT_SIZES):
        fail("QIcon enthält nicht alle Standardgrößen")
    circle = die.IconRenderer(profile=die.CircleProfile("#20242A"), sizes=(16,))
    if circle.render_image(die.IconAppearance("#F4C542", "#FFFFFF"), 16).pixelColor(0, 0).alpha() != 0:
        fail("Kreisprofil nicht transparent")
    ok("Rendering aller Größen und Kreisprofil")

    controller = die.IconController(graphic_set)
    frames: list = []
    finished: list[bool] = []
    controller.iconChanged.connect(frames.append)
    controller.animationFinished.connect(lambda: finished.append(True))
    controller.set_appearance(die.IconAppearance("#087A38", "#FFFFFF", animation="blink_triple"))
    QTest.qWait(1600)
    alphas = [f.pixmap(QSize(16, 16), 1.0).toImage().pixelColor(0, 0).alpha() for f in frames]
    controller.dispose()
    if finished != [True] or controller.is_animating or alphas[-1] != 255 or alphas.count(64) != 3:
        fail(f"Controller-Lauf: finished={finished}, alphas={alphas}")
    ok(f"Controller mit echtem Timer: {len(frames)} Frames, beendet")
    del app

    smoke_args = ["--smoke", "--duration-ms", str(args.testlab_duration_ms)]
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONIOENCODING": "utf-8"}
    env.pop("PYTHONPATH", None)
    commands = {"python -m dynamic_icon_engine.testlab": [sys.executable, "-m", "dynamic_icon_engine.testlab"]}
    script_dir = Path(sysconfig.get_paths()["scripts"])
    console = shutil.which("dynamic-icon-testlab", path=str(script_dir))
    if console is None:
        fail(f"Konsolenskript dynamic-icon-testlab nicht in {script_dir}")
    commands["dynamic-icon-testlab"] = [console]
    for label, command in commands.items():
        result = subprocess.run(command + smoke_args, capture_output=True, text=True, timeout=120, env=env,
                                encoding="utf-8", errors="replace")
        if result.returncode != 0 or "testlab smoke: OK" not in result.stdout:
            fail(f"{label} --smoke: exit={result.returncode}\n{result.stdout}\n{result.stderr}")
        ok(f"{label} --smoke: {result.stdout.strip().splitlines()[-1]}")

    print("INSTALLED-SMOKE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
