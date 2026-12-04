"""Check built distributions (wheel + sdist) against the source tree.

Standard library only. Verifies that
  * ``dist`` holds exactly one wheel and one sdist of the version in pyproject/_version.py
    (and of ``--expect-version`` if given),
  * the wheel contains exactly the package files of ``src/<package>`` (byte-identical,
    without ``__pycache__``), plus its ``.dist-info`` - nothing else,
  * every resource named in the bundled graphic-set manifest is present,
  * the wheel RECORD hashes match the file contents,
  * wheel METADATA and sdist PKG-INFO agree with pyproject (name, version,
    Requires-Python, Requires-Dist) and carry ``License-Expression: MIT`` plus
    ``License-File: LICENSE``; both distributions contain exactly the byte-identical
    repo ``LICENSE``,
  * the sdist contains pyproject.toml, README and all package files and no private
    working material (``quellen/``, ``arbeitsdateien/``, private references, venvs, envs),
  * optional ``--sha256sums``: the hash file lists exactly these artefacts correctly.

Writes nothing. Exit code 0 = all checks passed.
Usage: python scripts/ci/check_dist.py dist [--root .] [--expect-version X.Y.Z] [--sha256sums FILE]
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import re
import sys
import tarfile
import tomllib
import zipfile
from email.parser import Parser
from pathlib import Path, PurePosixPath

FORBIDDEN_PARTS = ("quellen", "arbeitsdateien", "private_referenz", "release_workspace", ".venv", "venv",
                   "__pycache__", ".pytest_cache", "frozen_build", "nachweise")
FORBIDDEN_NAMES = re.compile(r"(^|/)(\.env(\..*)?|.*\.(whl|pyc|pyo|log|zip|exe|spec))$", re.IGNORECASE)


class Report:
    def __init__(self) -> None:
        self.failures: list[str] = []

    def check(self, ok: bool, message: str) -> bool:
        print(f"[{'OK' if ok else 'FEHLER'}] {message}")
        if not ok:
            self.failures.append(message)
        return ok


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "_", name).lower()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_files(package_dir: Path) -> dict[str, bytes]:
    files = {}
    for path in sorted(package_dir.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix not in (".pyc", ".pyo"):
            files[path.relative_to(package_dir.parent).as_posix()] = path.read_bytes()
    return files


def private_material(names: list[str]) -> list[str]:
    hits = []
    for name in names:
        parts = PurePosixPath(name).parts
        if any(part in FORBIDDEN_PARTS for part in parts) or FORBIDDEN_NAMES.search(name):
            hits.append(name)
    return hits


def check_metadata(report: Report, label: str, text: str, project: dict, version: str) -> None:
    meta = Parser().parsestr(text)
    report.check(normalize(meta.get("Name", "")) == normalize(project["name"]),
                 f"{label}: Name {meta.get('Name')!r}")
    report.check(meta.get("Version") == version, f"{label}: Version {meta.get('Version')!r} == {version!r}")
    report.check(meta.get("License-Expression") == "MIT",
                 f"{label}: License-Expression {meta.get('License-Expression')!r} == 'MIT'")
    report.check(meta.get_all("License-File") == ["LICENSE"],
                 f"{label}: License-File {meta.get_all('License-File')!r} == ['LICENSE']")
    expected_python = project.get("requires-python")
    report.check(meta.get("Requires-Python") == expected_python,
                 f"{label}: Requires-Python {meta.get('Requires-Python')!r} == {expected_python!r}")
    requires = [r for r in meta.get_all("Requires-Dist", []) if "extra ==" not in r]
    expected = list(project.get("dependencies", []))
    report.check(sorted(map(requirement_key, requires)) == sorted(map(requirement_key, expected)),
                 f"{label}: Requires-Dist {requires} == pyproject {expected}")


def requirement_key(requirement: str) -> tuple[str, frozenset[str], str]:
    """Order-insensitive comparison key for simple PEP 508 requirements."""
    requirement, _, marker = requirement.partition(";")
    match = re.match(r"\s*([A-Za-z0-9._-]+)\s*(\[[^\]]*\])?\s*(.*)", requirement)
    name, extras, spec = match.groups() if match else (requirement, "", "")
    specifiers = frozenset(s.replace(" ", "") for s in spec.strip("() ").split(",") if s.strip())
    return normalize(name) + (extras or "").replace(" ", ""), specifiers, marker.replace(" ", "")


def check_wheel(report: Report, wheel: Path, package: str, sources: dict[str, bytes], project: dict,
                version: str, license_bytes: bytes) -> None:
    with zipfile.ZipFile(wheel) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        dist_info = f"{normalize(project['name'])}-{version}.dist-info/"
        payload = {n: zf.read(n) for n in names if not n.startswith(dist_info)}
        report.check(set(payload) == set(sources),
                     f"Wheel enthält exakt die {len(sources)} Paketdateien aus src/ "
                     f"(fehlend: {sorted(set(sources) - set(payload))}, zusätzlich: {sorted(set(payload) - set(sources))})")
        differing = sorted(n for n in set(payload) & set(sources) if payload[n] != sources[n])
        report.check(not differing, f"Wheel-Dateien byte-identisch zu src/ (abweichend: {differing})")
        report.check(not private_material(names), f"Wheel ohne private/temporäre Dateien ({private_material(names)})")
        license_entries = [n for n in names if PurePosixPath(n).name == "LICENSE"]
        report.check(len(license_entries) == 1 and zf.read(license_entries[0]) == license_bytes,
                     f"Wheel enthält genau eine bytegleiche LICENSE ({license_entries})")
        report.check(all(n.startswith((f"{package}/", dist_info)) for n in names),
                     "Wheel enthält nur das Paket und seine dist-info")
        record_name = dist_info + "RECORD"
        bad_records = []
        if report.check(record_name in names, "Wheel RECORD vorhanden"):
            rows = list(csv.reader(io.StringIO(zf.read(record_name).decode("utf-8"))))
            recorded = {row[0] for row in rows}
            for row in rows:
                if row[0] == record_name:
                    continue
                algo, _, digest = row[1].partition("=")
                actual = base64.urlsafe_b64encode(hashlib.new(algo, zf.read(row[0])).digest()).rstrip(b"=").decode()
                if actual != digest:
                    bad_records.append(row[0])
            report.check(not bad_records and recorded == set(names),
                         f"RECORD-Hashes korrekt und vollständig (abweichend: {bad_records})")
        if report.check(dist_info + "METADATA" in names, "Wheel METADATA vorhanden"):
            check_metadata(report, "Wheel METADATA", zf.read(dist_info + "METADATA").decode("utf-8"), project, version)
        manifest_name = f"{package}/resources/default/manifest.json"
        if manifest_name in payload:
            manifest = json.loads(payload[manifest_name].decode("utf-8"))
            referenced = {spec["file"] for spec in manifest["layers"].values()}
            referenced |= {f for spec in manifest["layers"].values() for f in spec.get("sizes", {}).values()}
            present = {PurePosixPath(n).name for n in payload if n.startswith(f"{package}/resources/default/")}
            report.check(referenced <= present,
                         f"Alle {len(referenced)} Manifest-Ressourcen im Wheel (fehlend: {sorted(referenced - present)})")
            unreferenced = sorted(present - referenced - {"manifest.json"})
            report.check(not unreferenced, f"Keine unreferenzierten Ressourcen im Wheel ({unreferenced})")


def check_sdist(report: Report, sdist: Path, sources: dict[str, bytes], project: dict, version: str,
                license_bytes: bytes) -> None:
    prefix = f"{normalize(project['name'])}-{version}/"
    with tarfile.open(sdist, "r:gz") as tf:
        members = [m for m in tf.getmembers() if m.isfile()]
        names = [m.name for m in members]
        report.check(all(n.startswith(prefix) for n in names), f"sdist: alle Einträge unter {prefix}")
        report.check(not any(m.issym() or m.islnk() for m in tf.getmembers()), "sdist ohne Links")
        rel = {n[len(prefix):]: tf.extractfile(m).read() for n, m in zip(names, members)}
    for required in ("pyproject.toml", "PKG-INFO", project.get("readme", "README.md"), "LICENSE"):
        report.check(required in rel, f"sdist enthält {required}")
    report.check(rel.get("LICENSE") == license_bytes,
                 "sdist enthält genau die bytegleiche LICENSE aus dem Repo")
    missing = sorted(f"src/{n}" for n in sources if f"src/{n}" not in rel)
    differing = sorted(f"src/{n}" for n in sources if f"src/{n}" in rel and rel[f"src/{n}"] != sources[n])
    report.check(not missing and not differing,
                 f"sdist enthält alle Paketdateien byte-identisch (fehlend: {missing}, abweichend: {differing})")
    report.check(not private_material(list(rel)), f"sdist ohne private/temporäre Dateien ({private_material(list(rel))})")
    if "PKG-INFO" in rel:
        check_metadata(report, "sdist PKG-INFO", rel["PKG-INFO"].decode("utf-8"), project, version)
    print("sdist-Inhalt (ohne src/):", ", ".join(sorted(n for n in rel if not n.startswith("src/"))))


def check_sums(report: Report, sums: Path, artefacts: list[Path]) -> None:
    listed = {}
    for line in sums.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, _, name = line.partition("  ")
            listed[name.strip().lstrip("*")] = digest.strip()
    expected = {p.name: sha256(p.read_bytes()) for p in artefacts}
    report.check(listed == expected, f"{sums.name} listet exakt die Artefakte mit korrekten SHA-256")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dist", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--expect-version")
    parser.add_argument("--sha256sums", type=Path)
    args = parser.parse_args(argv)

    report = Report()
    root = args.root.resolve()
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    package_dirs = [p.parent for p in (root / "src").glob("*/__init__.py")]
    if len(package_dirs) != 1:
        print(f"[FEHLER] genau ein Paket unter src/ erwartet, gefunden: {package_dirs}")
        return 1
    package_dir = package_dirs[0]
    package = package_dir.name
    match = re.search(r"""__version__\s*=\s*["']([^"']+)["']""", (package_dir / "_version.py").read_text("utf-8"))
    version = match.group(1) if match else ""
    if "version" not in project.get("dynamic", []):
        report.check(project.get("version") == version, f"pyproject version {project.get('version')!r} == __version__ {version!r}")
    if args.expect_version is not None:
        report.check(version == args.expect_version, f"Version {version!r} == erwartet {args.expect_version!r}")

    license_path = root / "LICENSE"
    if report.check(license_path.is_file(), "LICENSE im Projektwurzelverzeichnis vorhanden"):
        license_bytes = license_path.read_bytes()
    else:
        license_bytes = b""
    report.check(project.get("license") == "MIT",
                 f"pyproject: license {project.get('license')!r} == 'MIT'")
    report.check(project.get("license-files") == ["LICENSE"],
                 f"pyproject: license-files {project.get('license-files')!r} == ['LICENSE']")
    sources = source_files(package_dir)
    stem = normalize(project["name"])
    wheels = sorted(args.dist.glob("*.whl"))
    sdists = sorted(args.dist.glob("*.tar.gz"))
    others = sorted(p.name for p in args.dist.iterdir() if p.is_file() and p not in wheels + sdists)
    report.check(len(wheels) == 1 and wheels[0].name == f"{stem}-{version}-py3-none-any.whl",
                 f"Genau ein Wheel {stem}-{version}-py3-none-any.whl (gefunden: {[p.name for p in wheels]})")
    report.check(len(sdists) == 1 and sdists[0].name == f"{stem}-{version}.tar.gz",
                 f"Genau ein sdist {stem}-{version}.tar.gz (gefunden: {[p.name for p in sdists]})")
    report.check(not others, f"Keine weiteren Dateien in {args.dist} ({others})")
    if wheels:
        check_wheel(report, wheels[0], package, sources, project, version, license_bytes)
    if sdists:
        check_sdist(report, sdists[0], sources, project, version, license_bytes)
    if args.sha256sums is not None:
        check_sums(report, args.sha256sums, wheels + sdists)
    for artefact in wheels + sdists:
        print(f"sha256 {sha256(artefact.read_bytes())}  {artefact.name}")

    if report.failures:
        print(f"DIST-CHECK: FEHLER ({len(report.failures)})")
        return 1
    print(f"DIST-CHECK: OK ({len(sources)} Paketdateien)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
