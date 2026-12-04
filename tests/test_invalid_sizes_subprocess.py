"""DIE-RV01: invalid render sizes must never abort the process.

Every case runs in a fresh interpreter so a Qt fatal error cannot be hidden by
the pytest process. The probe catches the documented exceptions and exits 0;
the parent asserts the real process exit code.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import dynamic_icon_engine

PROBE = r"""
import sys
from dynamic_icon_engine import CircleProfile, GraphicSetError, IconAppearance, IconRenderer

kind, raw = sys.argv[1], sys.argv[2]
if kind in ("int", "circle", "mask"):
    size = int(raw)
elif kind == "float":
    size = 1.5
elif kind == "str":
    size = "2"
elif kind == "bool":
    size = True
else:
    size = None
look = IconAppearance("#103C85", "#FFFFFF")
try:
    if kind == "mask":
        IconRenderer().graphic_set.foreground_mask(int(raw), False)
    elif kind == "circle":
        IconRenderer(profile=CircleProfile("#20242A"), sizes=(int(raw),)).render_image(look, int(raw))
    else:
        IconRenderer().render_image(look, size)
except (GraphicSetError, ValueError, TypeError):
    raise SystemExit(0)
raise SystemExit(0)
"""

CASES = [
    ("int", "1"), ("int", "2"),
    ("int", "0"), ("int", "-1"), ("int", "-999"),
    ("float", "1.5"), ("str", "22"), ("none", "0"), ("bool", "1"),
    ("circle", "1"), ("circle", "2"),
    ("mask", "1"), ("mask", "2"),
]


def run_probe(*args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONIOENCODING": "utf-8"}
    env["PYTHONPATH"] = str(Path(dynamic_icon_engine.__file__).resolve().parent.parent)
    return subprocess.run([sys.executable, "-c", PROBE, *args], env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)


def test_every_invalid_size_exits_cleanly():
    for kind, value in CASES:
        for attempt in range(3):
            result = run_probe(kind, value)
            assert result.returncode == 0, (
                f"kind={kind} value={value} attempt={attempt} exit={result.returncode}\n"
                f"stdout={result.stdout}\nstderr={result.stderr}"
            )


def test_too_small_sizes_raise_graphic_set_error_not_abort():
    # Size 1/2 are valid positive integers; the documented contract is a
    # catchable GraphicSetError because the safety margin needs >= 3 px.
    probe = (
        "from dynamic_icon_engine import GraphicSetError, IconAppearance, IconRenderer\n"
        "try:\n"
        "    IconRenderer().render_image(IconAppearance('#103C85', '#FFFFFF'), 2)\n"
        "except GraphicSetError:\n"
        "    print('caught')\n"
        "else:\n"
        "    raise SystemExit(3)\n"
    )
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONIOENCODING": "utf-8"}
    env["PYTHONPATH"] = str(Path(dynamic_icon_engine.__file__).resolve().parent.parent)
    result = subprocess.run([sys.executable, "-c", probe], env=env, capture_output=True,
                            text=True, encoding="utf-8", errors="replace", timeout=120)
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
    assert "caught" in result.stdout
