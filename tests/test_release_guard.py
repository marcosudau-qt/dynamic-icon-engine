"""Negative and positive cases for the release readiness guard.

The guard is the only thing between a manual dispatch and an upload; these tests
run it against throw-away git repositories and against the real candidate.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

TAG = "v1.2.3"
VERSION = "1.2.3"
BLOCKING_CLASSIFIER = "Private :: Do Not Upload"


def repo_root() -> Path:
    override = os.environ.get("DIE_REPO_ROOT")
    return Path(override).resolve() if override else Path(__file__).resolve().parents[1]


GUARD = repo_root() / "scripts" / "release" / "check_release_readiness.py"


def load_guard_module():
    spec = importlib.util.spec_from_file_location("die_release_guard", GUARD)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MIT_LICENSE = load_guard_module().MIT_LICENSE_TEXT


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def pyproject_text(*, version: str = VERSION, dynamic: bool = True, license_value: str = "MIT",
                   license_files: list[str] | None = None, classifiers: list[str] | None = None,
                   static_version_too: bool = False) -> str:
    classifiers = classifiers if classifiers is not None else ["Programming Language :: Python :: 3"]
    license_files = license_files if license_files is not None else ["LICENSE"]
    lines = [
        "[build-system]",
        'requires = ["setuptools>=77"]',
        'build-backend = "setuptools.build_meta"',
        "",
        "[project]",
        'name = "dynamic-icon-engine"',
    ]
    if dynamic:
        lines.append('dynamic = ["version"]')
    if not dynamic or static_version_too:
        lines.append(f'version = "{version}"')
    lines += [
        f'license = "{license_value}"',
        f"license-files = {json.dumps(license_files)}",
        'requires-python = ">=3.12"',
        f"classifiers = {json.dumps(classifiers)}",
        'dependencies = ["PySide6>=6.8,<7"]',
        "",
    ]
    return "\n".join(lines)


def make_repo(tmp_path: Path, **options) -> tuple[Path, str]:
    root = tmp_path / "repo"
    root.mkdir()
    license_file = options.pop("license_file", True)
    license_text = options.pop("license_text", MIT_LICENSE)
    write(root / "pyproject.toml", pyproject_text(**options))
    write(root / "src" / "dynamic_icon_engine" / "_version.py", f'__version__ = "{VERSION}"\n')
    if license_file:
        write(root / "LICENSE", license_text)
    identity = ["-c", "user.name=AP04", "-c", "user.email=ap04@example.invalid"]
    assert git(root, "init", "-q").returncode == 0
    assert git(root, "add", ".").returncode == 0
    assert git(root, *identity, "commit", "-q", "-m", "fixture").returncode == 0
    assert git(root, *identity, "tag", "-a", TAG, "-m", "release").returncode == 0
    commit = git(root, "rev-parse", "HEAD").stdout.strip()
    return root, commit


def run_guard(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([sys.executable, str(GUARD), "--root", str(root), *args], cwd=root, env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)


def test_guard_passes_a_consistent_dynamic_version(tmp_path):
    root, commit = make_repo(tmp_path)
    candidate = tmp_path / "candidate"
    assert git(root, "worktree", "add", "--detach", str(candidate), TAG).returncode == 0
    result = run_guard(root, "--candidate", str(candidate), "--tag", TAG,
                       "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "RELEASE-GUARD: OK" in result.stdout
    assert "Kandidat" in result.stdout


def test_guard_wrong_confirmation_blocks(tmp_path):
    root, commit = make_repo(tmp_path)
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", "v9.9.9")
    assert result.returncode == 1
    assert "Bestätigung" in result.stdout


def test_guard_wrong_expected_commit_blocks(tmp_path):
    root, _ = make_repo(tmp_path)
    result = run_guard(root, "--tag", TAG, "--expected-commit", "0" * 40, "--confirm", TAG)
    assert result.returncode == 1
    assert "Erwarteter Commit" in result.stdout


def test_guard_requires_annotated_tag(tmp_path):
    root, commit = make_repo(tmp_path)
    assert git(root, "tag", "-d", TAG).returncode == 0
    assert git(root, "tag", TAG).returncode == 0
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 1
    assert "annotiert" in result.stdout


def test_guard_version_mismatch_blocks(tmp_path):
    root, commit = make_repo(tmp_path)
    write(root / "src" / "dynamic_icon_engine" / "_version.py", '__version__ = "1.2.4"\n')
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 1
    assert "__version__" in result.stdout


def test_guard_proprietary_license_blocks(tmp_path):
    root, commit = make_repo(tmp_path, license_value="LicenseRef-Proprietary")
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 1
    assert "exakt 'MIT'" in result.stdout


def test_guard_apache_license_blocks(tmp_path):
    root, commit = make_repo(tmp_path, license_value="Apache-2.0")
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 1
    assert "exakt 'MIT'" in result.stdout


@pytest.mark.parametrize("mutation", ["liability", "copyright", "holder"])
def test_guard_rejects_altered_mit_text(tmp_path, mutation):
    text = MIT_LICENSE
    if mutation == "liability":
        text = text.replace("IN NO EVENT SHALL THE", "UNDER NO CIRCUMSTANCES SHALL THE")
    elif mutation == "copyright":
        text = text.replace("Copyright (c) 2026 marcosudau-vps\n", "")
    elif mutation == "holder":
        text = text.replace("marcosudau-vps", "someone-else")
    assert text != MIT_LICENSE
    root, commit = make_repo(tmp_path, license_text=text)
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 1
    assert "Standard-MIT-Text" in result.stdout


@pytest.mark.parametrize("license_files", [[], ["LICENSE", "NOTICE"], ["COPYING"]])
def test_guard_license_files_must_be_exactly_license(tmp_path, license_files):
    root, commit = make_repo(tmp_path, license_files=license_files)
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 1
    assert "license-files" in result.stdout


def test_guard_upload_blocking_classifier_blocks(tmp_path):
    root, commit = make_repo(tmp_path, classifiers=["Programming Language :: Python :: 3", BLOCKING_CLASSIFIER])
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 1
    assert BLOCKING_CLASSIFIER in result.stdout


def test_guard_missing_license_file_blocks(tmp_path):
    root, commit = make_repo(tmp_path)
    (root / "LICENSE").unlink()
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 1
    assert "LICENSE im Projektwurzelverzeichnis vorhanden" in result.stdout


def test_guard_static_and_dynamic_version_together_blocks(tmp_path):
    root, commit = make_repo(tmp_path, static_version_too=True)
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG)
    assert result.returncode == 1
    assert "nicht zusätzlich statisch" in result.stdout


def test_guard_bad_tag_format_blocks(tmp_path):
    root, commit = make_repo(tmp_path)
    result = run_guard(root, "--tag", "1.2.3", "--expected-commit", commit, "--confirm", "1.2.3")
    assert result.returncode == 1
    assert "Form" in result.stdout


def test_guard_rejects_empty_dist_directory(tmp_path):
    root, commit = make_repo(tmp_path)
    (root / "dist").mkdir()
    result = run_guard(root, "--tag", TAG, "--expected-commit", commit, "--confirm", TAG, "--dist", "dist")
    assert result.returncode == 1
    assert "Genau ein Wheel" in result.stdout


def test_candidate_guard_status_is_ready():
    # The released candidate must pass the exact MIT/licence checks locally.
    version_source = (repo_root() / "src" / "dynamic_icon_engine" / "_version.py").read_text(encoding="utf-8")
    version = re.search(r'''__version__\s*=\s*["']([^"']+)["']''', version_source).group(1)
    result = run_guard(repo_root(), "--tag", f"v{version}", "--skip-git")
    assert result.returncode == 0, result.stdout
    assert "RELEASE-GUARD: OK" in result.stdout
