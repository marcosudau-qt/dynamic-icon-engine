"""Test lab command line smoke, offscreen, without a real tray."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

import dynamic_icon_engine


def repo_root() -> Path:
    override = os.environ.get("DIE_REPO_ROOT")
    return Path(override).resolve() if override else Path(__file__).resolve().parents[1]


def run_testlab(*args: str, timeout: int = 180) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONIOENCODING": "utf-8"}
    env["PYTHONPATH"] = str(Path(dynamic_icon_engine.__file__).resolve().parent.parent)
    return subprocess.run([sys.executable, "-m", "dynamic_icon_engine.testlab", *args], cwd=repo_root(),
                          env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def test_cli_help_lists_smoke_options():
    result = run_testlab("--help", timeout=60)
    assert result.returncode == 0, result.stderr
    for option in ("--smoke", "--screenshot", "--duration-ms", "--color-scheme"):
        assert option in result.stdout


def test_cli_smoke_runs_all_reference_cases_offscreen():
    result = run_testlab("--smoke", "--duration-ms", "1")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "testlab smoke: OK (13 Testfälle)" in result.stdout


def test_tray_button_reports_missing_tray_instead_of_faking_one(qapp):
    from PySide6.QtWidgets import QSystemTrayIcon

    from dynamic_icon_engine.testlab.window import TestLabWindow

    if QSystemTrayIcon.isSystemTrayAvailable():
        pytest.skip("real system tray present; native tray interaction is out of scope")
    window = TestLabWindow()
    try:
        window.toggle_tray()
        assert window._tray is None
        assert "Kein System-Tray" in window.status.text()
    finally:
        window.close()
