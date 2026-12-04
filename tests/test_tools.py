"""Repository tools: non-frozen smoke, derivation safety, Qt reference comparison."""

from __future__ import annotations

import ast
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import dynamic_icon_engine

NETWORK_MODULES = {"urllib", "requests", "http", "socket", "ftplib", "smtplib", "aiohttp", "httpx"}


def repo_root() -> Path:
    override = os.environ.get("DIE_REPO_ROOT")
    return Path(override).resolve() if override else Path(__file__).resolve().parents[1]


def run_tool(script: Path, *args: str, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONIOENCODING": "utf-8"}
    env["PYTHONPATH"] = str(Path(dynamic_icon_engine.__file__).resolve().parent.parent)
    return subprocess.run([sys.executable, str(script), *args], cwd=repo_root(), env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def resource_snapshot(directory: Path | None = None) -> dict[str, str]:
    directory = directory or Path(str(dynamic_icon_engine.default_graphic_set_location()))
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(directory.iterdir()) if p.is_file()}


def test_frozen_smoke_runs_unfrozen_from_source():
    result = run_tool(repo_root() / "tools" / "frozen_smoke" / "frozen_smoke.py")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "frozen: False" in result.stdout
    assert "FROZEN-SMOKE OK" in result.stdout


def test_derive_tool_never_downloads_and_never_deletes_masks_without_sources():
    root = repo_root()
    tool = root / "tools" / "derive_default_graphic_set.py"
    tree = ast.parse(tool.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported & NETWORK_MODULES == set()

    sources = root / "quellen"
    if sources.exists():
        # The private originals must not be present in the public candidate; never derive here.
        import pytest

        pytest.skip("private source graphics present in this checkout; derivation is out of scope")

    installed = Path(str(dynamic_icon_engine.default_graphic_set_location()))
    target = root / "src" / "dynamic_icon_engine" / "resources" / "default"
    before_installed, before_target = resource_snapshot(installed), resource_snapshot(target)
    result = run_tool(tool)
    assert result.returncode != 0
    assert "Bild ist leer" in result.stderr or "nicht gefunden" in result.stderr
    assert resource_snapshot(installed) == before_installed
    assert resource_snapshot(target) == before_target
    assert not (root / "quellen").exists()


def test_compare_circle_tool_writes_reference_image(tmp_path):
    output = tmp_path / "compare_circle.png"
    result = run_tool(repo_root() / "tools" / "compare_circle.py", str(output))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "exact static reference match" in result.stdout
    assert output.is_file() and output.stat().st_size > 0
