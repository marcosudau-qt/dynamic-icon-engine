"""Release guard: refuse to publish unless tag, version, commit, licence and approval agree.

Used by the active release workflow before anything is built, and locally to see
why a candidate is not releasable. Standard library + ``git`` only. Exit code 0 means
every check passed; 1 means at least one check failed (all failures are listed).

Checks
  * tag has the form ``v<major>.<minor>.<patch>`` (optional ``a``/``b``/``rc`` suffix),
    exists as an *annotated* tag and is not created here (tags are never created)
  * ``HEAD`` (or ``--candidate`` when given) is exactly the tagged commit and equals
    ``--expected-commit`` (full SHA)
  * the tagged commit is contained in ``--branch`` (e.g. ``origin/main``), if given
  * ``--confirm`` repeats the tag (explicit manual approval of this exact version)
  * ``[project].version`` (unless dynamic) and ``__version__`` in ``_version.py``
    equal the tag version
  * licence/release status: exactly ``license = "MIT"`` (PEP 639),
    ``license-files = ["LICENSE"]``, the complete standard MIT text with
    ``Copyright (c) 2026 marcosudau-vps`` in ``LICENSE``, and no
    ``Private :: Do Not Upload`` classifier
  * ``--dist``: exactly one wheel and one sdist of this version (deep checks: check_dist.py)

Usage:
  python scripts/release/check_release_readiness.py --tag v1.2.3 \
      --expected-commit <40-or-64-hex> --confirm v1.2.3 [--branch origin/main] \
      [--candidate candidate] [--dist dist]
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tomllib
from pathlib import Path

TAG_PATTERN = re.compile(r"v(?P<version>\d+\.\d+\.\d+(?:(?:a|b|rc)\d+)?)")
SHA_PATTERN = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
VERSION_ASSIGNMENT = re.compile(r"""^__version__\s*=\s*["']([^"']+)["']\s*$""", re.MULTILINE)
BLOCKING_CLASSIFIER = "Private :: Do Not Upload"
QUALIFIED_LICENSE = "MIT"
QUALIFIED_LICENSE_FILE = "LICENSE"
MIT_LICENSE_TEXT = """MIT License

Copyright (c) 2026 marcosudau-vps

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


def normalize_license_text(text: str) -> str:
    """Line-ending and trailing-space tolerant form for the exact text check."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in text.splitlines()).strip()


class Report:
    def __init__(self) -> None:
        self.failures: list[str] = []

    def check(self, ok: bool, message: str) -> bool:
        print(f"[{'OK' if ok else 'FEHLER'}] {message}")
        if not ok:
            self.failures.append(message)
        return ok


def git(root: Path, *args: str) -> str | None:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def find_version_file(root: Path) -> Path | None:
    candidates = sorted((root / "src").glob("*/_version.py"))
    return candidates[0] if len(candidates) == 1 else None


def check_git(report: Report, root: Path, tag: str, expected_commit: str | None, branch: str | None,
              candidate: Path | None = None) -> None:
    ref = f"refs/tags/{tag}"
    if not report.check(git(root, "rev-parse", "-q", "--verify", ref) is not None,
                        f"Tag {tag} existiert (wird nie automatisch erzeugt)"):
        return
    report.check(git(root, "cat-file", "-t", ref) == "tag", f"Tag {tag} ist annotiert")
    tag_commit = git(root, "rev-parse", f"{ref}^{{commit}}")
    head = git(candidate if candidate is not None else root, "rev-parse", "HEAD")
    where = "Kandidat" if candidate is not None else "HEAD"
    report.check(tag_commit is not None and tag_commit == head,
                 f"{where} {head} ist exakt der getaggte Commit {tag_commit}")
    if expected_commit is not None:
        report.check(SHA_PATTERN.fullmatch(expected_commit) is not None and expected_commit == tag_commit,
                     f"Erwarteter Commit {expected_commit!r} (volle SHA) entspricht dem Tag")
    if branch:
        contained = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", ref, branch],
                                   capture_output=True).returncode == 0
        report.check(contained, f"Getaggter Commit ist in {branch} enthalten")


def check_versions(report: Report, root: Path, version: str, project: dict,
                   candidate: Path | None = None) -> None:
    dynamic = project.get("dynamic", [])
    if "version" in dynamic:
        report.check("version" not in project, "pyproject: version ist dynamisch und nicht zusätzlich statisch")
    else:
        report.check(project.get("version") == version,
                     f"pyproject [project].version {project.get('version')!r} == Tag-Version {version!r}")
    version_file = find_version_file(candidate if candidate is not None else root)
    if report.check(version_file is not None, "Genau eine src/*/_version.py vorhanden"):
        match = VERSION_ASSIGNMENT.search(version_file.read_text(encoding="utf-8"))
        found = match.group(1) if match else None
        report.check(found == version, f"__version__ {found!r} == Tag-Version {version!r}")


def check_license(report: Report, root: Path, project: dict) -> None:
    report.check(project.get("license") == QUALIFIED_LICENSE,
                 f"pyproject: [project].license ist exakt {QUALIFIED_LICENSE!r} (PEP 639)")
    report.check(project.get("license-files") == [QUALIFIED_LICENSE_FILE],
                 f"pyproject: license-files ist exakt [{QUALIFIED_LICENSE_FILE!r}]")
    license_path = root / QUALIFIED_LICENSE_FILE
    if report.check(license_path.is_file(), f"{QUALIFIED_LICENSE_FILE} im Projektwurzelverzeichnis vorhanden"):
        try:
            actual = normalize_license_text(license_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as exc:
            report.check(False, f"{QUALIFIED_LICENSE_FILE} lesbar ({exc})")
        else:
            report.check(actual == normalize_license_text(MIT_LICENSE_TEXT),
                         f"{QUALIFIED_LICENSE_FILE} enthält den vollständigen Standard-MIT-Text "
                         "mit Copyright (c) 2026 marcosudau-vps")
    classifiers = project.get("classifiers", [])
    report.check(BLOCKING_CLASSIFIER not in classifiers,
                 f"Classifier {BLOCKING_CLASSIFIER!r} ist entfernt (Veröffentlichung freigegeben)")


def check_dist(report: Report, dist: Path, name: str, version: str) -> None:
    stem = re.sub(r"[-_.]+", "_", name).lower()
    wheels = sorted(dist.glob("*.whl"))
    sdists = sorted(dist.glob("*.tar.gz"))
    report.check(len(wheels) == 1 and wheels[0].name.startswith(f"{stem}-{version}-"),
                 f"Genau ein Wheel {stem}-{version}-*.whl in {dist} (gefunden: {[p.name for p in wheels]})")
    report.check(len(sdists) == 1 and sdists[0].name == f"{stem}-{version}.tar.gz",
                 f"Genau ein sdist {stem}-{version}.tar.gz in {dist} (gefunden: {[p.name for p in sdists]})")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tag", required=True)
    parser.add_argument("--expected-commit")
    parser.add_argument("--confirm")
    parser.add_argument("--branch", help="ref that must contain the tagged commit, e.g. origin/main")
    parser.add_argument("--candidate", type=Path,
                        help="optional worktree of the tag commit; metadata/version are read there")
    parser.add_argument("--dist", type=Path, help="directory with the built distributions")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--skip-git", action="store_true", help="only metadata/licence checks (diagnostics)")
    args = parser.parse_args(argv)

    report = Report()
    root = args.root.resolve()
    candidate = (root / args.candidate).resolve() if args.candidate is not None else None
    metadata_root = candidate if candidate is not None else root
    match = TAG_PATTERN.fullmatch(args.tag)
    report.check(match is not None, f"Tag {args.tag!r} hat die Form vX.Y.Z[aN|bN|rcN]")
    version = match.group("version") if match else ""
    if args.confirm is not None or not args.skip_git:
        report.check(args.confirm == args.tag, "Bestätigung wiederholt exakt den Tag (manuelle Freigabe)")
    try:
        project = tomllib.loads((metadata_root / "pyproject.toml").read_text(encoding="utf-8")).get("project", {})
    except (OSError, tomllib.TOMLDecodeError) as exc:
        report.check(False, f"pyproject.toml lesbar ({exc})")
        project = {}
    if not args.skip_git:
        report.check(args.expected_commit is not None, "Erwarteter Commit ist angegeben")
        check_git(report, root, args.tag, args.expected_commit, args.branch, candidate)
    if match:
        check_versions(report, root, version, project, candidate)
    check_license(report, metadata_root, project)
    if args.dist is not None and match:
        check_dist(report, args.dist, str(project.get("name", "")), version)

    if report.failures:
        print(f"RELEASE-GUARD: BLOCKIERT ({len(report.failures)} Fehler)")
        return 1
    print("RELEASE-GUARD: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
