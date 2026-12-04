"""Policy check for the GitHub Actions workflows of this repository (needs PyYAML).

Complements schema validation (check-jsonschema) with project rules:
  * every third-party action is pinned to a full commit SHA with a version comment
  * no ``pull_request_target`` / ``workflow_run`` triggers
  * explicit top-level ``permissions``; CI is read-only and uses no secrets
  * ``actions/checkout`` never persists credentials
  * no ``${{ inputs.* }}`` / ``${{ github.event.* }}`` / ``${{ github.head_ref }}`` expansion inside ``run:``
  * ``setup-python`` versions satisfy ``requires-python``
  * release qualification reuses CI for the exact default-branch SHA, before any tag;
    immutable artifact ID and manifest hash bind write jobs, manual environment and
    version/commit approvals gate annotated tag creation and publishing, dry run is read-only.


Usage: python scripts/ci/check_workflows.py [--root .] [--allow-active-release]
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path

import yaml

SHA_REF = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
VERSION_COMMENT = re.compile(r"@[0-9a-f]{40}\s+#\s*v\d+(\.\d+)*\s*$")
SECRETS_EXPRESSION = re.compile(r"\$\{\{[^}]*secrets\.")
ENV_EXPRESSION = re.compile(r"^\$\{\{\s*env\.(\w+)\s*\}\}$")
UNSAFE_EXPANSION = re.compile(r"\$\{\{\s*(inputs\.|github\.event\.|github\.head_ref)")
USES_LINE = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)")
PUBLISH_ACTION = "pypa/gh-action-pypi-publish@"
QUALIFIED_SOURCE_DATE_EPOCH = "1796342400"


class Report:
    def __init__(self, verbose: bool = False) -> None:
        self.failures: list[str] = []
        self.passed = 0
        self.verbose = verbose

    def check(self, ok: bool, message: str) -> bool:
        if not ok:
            self.failures.append(message)
            print(f"[FEHLER] {message}")
        else:
            self.passed += 1
            if self.verbose:
                print(f"[OK] {message}")
        return ok


def triggers(workflow: dict) -> dict:
    on = workflow.get("on", workflow.get(True))  # PyYAML reads the bare key `on` as True
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return {name: None for name in on}
    return dict(on or {})


def steps(job: dict) -> list[dict]:
    return list(job.get("steps") or [])


def min_python(root: Path) -> tuple[int, ...]:
    spec = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["requires-python"]
    match = re.search(r">=\s*(\d+(?:\.\d+)*)", spec)
    return tuple(int(x) for x in match.group(1).split(".")) if match else (0,)


def check_common(report: Report, name: str, text: str, workflow: dict, minimum: tuple[int, ...]) -> None:
    on = triggers(workflow)
    report.check(not {"pull_request_target", "workflow_run"} & set(on),
                 f"{name}: kein pull_request_target/workflow_run")
    report.check("permissions" in workflow, f"{name}: explizite Top-Level-permissions")
    for line_no, line in enumerate(text.splitlines(), 1):
        match = USES_LINE.match(line)
        if match is None or match.group(1).startswith("./"):
            continue
        ref = match.group(1).strip("'\"")
        report.check(SHA_REF.match(ref) is not None and VERSION_COMMENT.search(line) is not None,
                     f"{name}:{line_no}: {ref} ist per Commit-SHA mit Versionskommentar gepinnt")
    for job_name, job in workflow.get("jobs", {}).items():
        for step in steps(job):
            uses = step.get("uses", "")
            if uses.startswith("actions/checkout@"):
                report.check((step.get("with") or {}).get("persist-credentials") is False,
                             f"{name}/{job_name}: checkout mit persist-credentials: false")
            if uses.startswith("actions/setup-python@"):
                version = str((step.get("with") or {}).get("python-version", ""))
                env_ref = ENV_EXPRESSION.match(version)
                if env_ref:
                    version = str((workflow.get("env") or {}).get(env_ref.group(1), version))
                parsed = tuple(int(x) for x in re.findall(r"\d+", version)[:2])
                report.check(bool(parsed) and parsed >= minimum[:2],
                             f"{name}/{job_name}: python-version {version!r} erfüllt requires-python >= {minimum}")
            run = step.get("run", "")
            report.check(not UNSAFE_EXPANSION.search(run),
                         f"{name}/{job_name}/{step.get('name', '?')}: keine unsicheren Ausdrücke in run")


def check_ci(report: Report, workflow: dict, text: str) -> None:
    report.check(workflow.get("permissions") == {"contents": "read"}, "ci: Top-Level-permissions nur contents: read")
    report.check((workflow.get("env") or {}).get("SOURCE_DATE_EPOCH") == QUALIFIED_SOURCE_DATE_EPOCH,
                 f"ci: SOURCE_DATE_EPOCH ist fest {QUALIFIED_SOURCE_DATE_EPOCH}")
    for job_name, job in workflow.get("jobs", {}).items():
        perms = job.get("permissions")
        report.check(perms is None or all(v in ("read", "none") for v in perms.values()),
                     f"ci/{job_name}: keine Schreibrechte")
    report.check(not SECRETS_EXPRESSION.search(text), "ci: kein Zugriff auf secrets")
    report.check(PUBLISH_ACTION not in text and "gh release" not in text, "ci: keine Veröffentlichung")
    report.check({"push", "pull_request"} <= set(triggers(workflow)), "ci: läuft bei push und pull_request")


def check_release(report: Report, workflow: dict, text: str, ci_text: str) -> None:
    # Preserve the structural/schema/common checks; the new policy checks the pre-tag graph.
    from pretag_policy import self_test
    problems = self_test(text, ci_text)
    for problem in problems:
        report.check(False, problem)
    report.check(not problems, "pre-tag release policy, including negative cases")
    report.check(set(triggers(workflow)) == {"workflow_dispatch"}, "release: manual only")
    for job_name, job in workflow.get("jobs", {}).items():
        perms = job.get("permissions") or {}
        report.check(perms.get("id-token") != "write" or job_name == "pypi", "OIDC only in pypi")
        report.check(perms.get("contents") != "write" or job_name in ("tag", "github-release"),
                     "write permissions only after qualification")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--allow-active-release", action="store_true")
    parser.add_argument("-v", "--verbose", action="store_true", help="also list passed checks")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    workflows = root / ".github" / "workflows"
    report = Report(args.verbose)
    minimum = min_python(root)

    ci_path = workflows / "ci.yml"
    active_release = workflows / "release.yml"
    disabled_release = workflows / "release.yml.disabled"
    report.check(active_release.exists(), "release.yml ist aktiv")
    report.check(not disabled_release.exists(), "kein release.yml.disabled mehr vorhanden")
    release_path = active_release
    active = sorted(p.name for p in workflows.glob("*.y*ml"))
    report.check(set(active) <= {"ci.yml", "release.yml"}, f"Nur erwartete aktive Workflows ({active})")

    for path, specific in ((ci_path, check_ci), (release_path, lambda report, workflow, text: check_release(report, workflow, text, ci_path.read_text(encoding="utf-8")))):
        if not report.check(path.is_file(), f"{path.relative_to(root).as_posix()} vorhanden"):
            continue
        text = path.read_text(encoding="utf-8")
        workflow = yaml.safe_load(text)
        check_common(report, path.name, text, workflow, minimum)
        specific(report, workflow, text)

    if report.failures:
        print(f"WORKFLOW-CHECK: FEHLER ({len(report.failures)})")
        return 1
    print(f"WORKFLOW-CHECK: OK ({report.passed} Prüfungen)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
