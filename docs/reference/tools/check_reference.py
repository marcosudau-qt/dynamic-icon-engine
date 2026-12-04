"""Deterministic coverage check of the reference documentation against ``src/`` and ``tests/``.

Standard library only. The engine is *not* imported (no PySide6 needed): every
fact is read with :mod:`ast` / :mod:`json` from the source tree.

Checked against ``docs/reference/api_inventory.json``:

1. ``dynamic_icon_engine.__all__`` equals the set of inventory entries with
   ``"exported": true``; each export's origin module matches.
2. Every exported symbol exists in its module with the documented kind,
   signature (parameter names, kinds, annotations, defaults), value (constants),
   public members (methods, properties, dataclass fields, Qt signals) and, for
   ``GENERIC_PRESETS``, the preset values.
3. Every public (non-underscore) module-level name of a core module is either
   exported or listed in ``"submodule_names"`` with a stability status, so no
   name is silently promised or silently forgotten.
4. The graphic-set manifest format (constants in ``graphic_set.py`` and keys of
   the bundled ``manifest.json``) matches ``"formats"``.
5. The test-lab command line (``argparse`` options) and console script match.
6. Each documented anchor (``"doc"``) exists as a heading in the reference and
   each public member name occurs in that document.
7. Test evidence: for each exported symbol and member, the test files that
   mention it are computed. Symbols/members without any mention must be listed
   as ``"test_gap"`` with a reason, and a listed gap must really be a gap.
8. Relative Markdown links in ``docs/developer-guide`` and ``docs/reference``
   resolve (file and heading anchor). Targets that other work packages still
   have to deliver are listed in ``"pending_link_targets"`` and only warn.

Usage::

    python docs/reference/tools/check_reference.py [--root REPO] [--strict] [--json]
    python docs/reference/tools/check_reference.py --skeleton   # print facts found in src/

Exit codes: 0 = consistent (warnings allowed unless ``--strict``),
1 = mismatch found, 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

PACKAGE = "dynamic_icon_engine"
INVENTORY = Path("docs/reference/api_inventory.json")
DOC_DIRS = (Path("docs/developer-guide"), Path("docs/reference"))
PROTOCOL_DUNDERS = {"__contains__", "__iter__", "__len__", "__call__", "__getitem__", "__eq__", "__hash__"}
_LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")


# --------------------------------------------------------------------------- AST facts
def _unparse(node: ast.AST | None) -> str | None:
    return None if node is None else ast.unparse(node)


def _params(fn: ast.FunctionDef, *, drop_first: bool) -> list[dict[str, Any]]:
    a = fn.args
    out: list[dict[str, Any]] = []
    positional = [*a.posonlyargs, *a.args]
    defaults: list[ast.expr | None] = [None] * (len(positional) - len(a.defaults)) + list(a.defaults)
    for index, (arg, default) in enumerate(zip(positional, defaults)):
        if drop_first and index == 0:
            continue
        kind = "positional_only" if arg in a.posonlyargs else "positional_or_keyword"
        out.append({"name": arg.arg, "kind": kind, "annotation": _unparse(arg.annotation),
                    "default": _unparse(default)})
    if a.vararg:
        out.append({"name": a.vararg.arg, "kind": "var_positional", "annotation": _unparse(a.vararg.annotation),
                    "default": None})
    for arg, default in zip(a.kwonlyargs, a.kw_defaults):
        out.append({"name": arg.arg, "kind": "keyword_only", "annotation": _unparse(arg.annotation),
                    "default": _unparse(default)})
    if a.kwarg:
        out.append({"name": a.kwarg.arg, "kind": "var_keyword", "annotation": _unparse(a.kwarg.annotation),
                    "default": None})
    return out


def _decorators(fn: ast.FunctionDef) -> set[str]:
    return {_unparse(d) or "" for d in fn.decorator_list}


def _is_dataclass(cls: ast.ClassDef) -> bool:
    return any("dataclass" in (_unparse(d) or "") for d in cls.decorator_list)


def _member_facts(cls: ast.ClassDef) -> dict[str, dict[str, Any]]:
    members: dict[str, dict[str, Any]] = {}
    dataclass = _is_dataclass(cls)
    for node in cls.body:
        if isinstance(node, ast.FunctionDef):
            name = node.name
            if name.startswith("_") and name not in PROTOCOL_DUNDERS and name != "__init__":
                continue
            decorators = _decorators(node)
            if "property" in decorators:
                members[name] = {"kind": "property", "returns": _unparse(node.returns)}
            elif "classmethod" in decorators:
                members[name] = {"kind": "classmethod", "params": _params(node, drop_first=True),
                                 "returns": _unparse(node.returns)}
            elif "staticmethod" in decorators:
                members[name] = {"kind": "staticmethod", "params": _params(node, drop_first=False),
                                 "returns": _unparse(node.returns)}
            else:
                members[name] = {"kind": "method", "params": _params(node, drop_first=True),
                                 "returns": _unparse(node.returns)}
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
            if name.startswith("_"):
                continue
            kind = "field" if dataclass else "class_attribute"
            members[name] = {"kind": kind, "annotation": _unparse(node.annotation), "default": _unparse(node.value)}
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name.startswith("_"):
                continue
            value = node.value
            if isinstance(value, ast.Call) and _unparse(value.func) == "Signal":
                members[name] = {"kind": "signal", "args": [_unparse(x) for x in value.args]}
            else:
                members[name] = {"kind": "class_attribute", "value": _unparse(value)}
    return members


def _module_facts(path: Path) -> dict[str, dict[str, Any]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    facts: dict[str, dict[str, Any]] = {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            facts[node.name] = {"kind": "class", "bases": [_unparse(b) for b in node.bases],
                                "dataclass": _is_dataclass(node), "members": _member_facts(node)}
        elif isinstance(node, ast.FunctionDef):
            facts[node.name] = {"kind": "function", "params": _params(node, drop_first=False),
                                "returns": _unparse(node.returns)}
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            facts[node.target.id] = {"kind": "constant", "annotation": _unparse(node.annotation),
                                     "value": _unparse(node.value), "_node": node.value}
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    facts[target.id] = {"kind": "constant", "annotation": None,
                                        "value": _unparse(node.value), "_node": node.value}
    return facts


def _init_exports(init_path: Path) -> tuple[list[str], dict[str, str]]:
    tree = ast.parse(init_path.read_text(encoding="utf-8"))
    exported: list[str] = []
    origin: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module:
            for alias in node.names:
                origin[alias.asname or alias.name] = f"{PACKAGE}.{node.module}"
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            exported = list(ast.literal_eval(node.value))
    return exported, origin


def _presets(node: ast.AST) -> dict[str, dict[str, Any]]:
    """Read ``MappingProxyType({name: AnimationDefinition(**kw)})`` literally."""
    result: dict[str, dict[str, Any]] = {}
    call = node if isinstance(node, ast.Call) else None
    mapping = call.args[0] if call and call.args else None
    if not isinstance(mapping, ast.Dict):
        return result
    for key, value in zip(mapping.keys, mapping.values):
        if isinstance(key, ast.Constant) and isinstance(value, ast.Call):
            result[key.value] = {kw.arg: (_unparse(kw.value)) for kw in value.keywords}
    return result


def _cli_options(path: Path) -> list[dict[str, Any]]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    options = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument":
            flags = [a.value for a in node.args if isinstance(a, ast.Constant)]
            kw = {k.arg: _unparse(k.value) for k in node.keywords if k.arg}
            options.append({"flags": flags, **{k: kw[k] for k in sorted(kw)}})
    return options


def _console_scripts(pyproject: Path) -> dict[str, str]:
    scripts: dict[str, str] = {}
    section = None
    for line in pyproject.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            section = stripped
            continue
        if section == "[project.scripts]" and "=" in stripped:
            key, value = (part.strip().strip('"') for part in stripped.split("=", 1))
            scripts[key] = value
    return scripts


# --------------------------------------------------------------------------- markdown
def _slug(text: str) -> str:
    text = re.sub(r"[`*]", "", text.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def _anchors(md: Path) -> set[str]:
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    in_fence = False
    for line in md.read_text(encoding="utf-8").splitlines():
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = _HEADING.match(line)
        if match:
            slug = _slug(match.group(2))
            n = counts.get(slug, 0)
            anchors.add(slug if n == 0 else f"{slug}-{n}")
            counts[slug] = n + 1
    return anchors


def _links(md: Path) -> list[tuple[int, str]]:
    links: list[tuple[int, str]] = []
    in_fence = False
    for lineno, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for target in _LINK.findall(re.sub(r"`[^`]*`", "", line)):
            links.append((lineno, target))
    return links


# --------------------------------------------------------------------------- checking
class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: list[str] = []

    def error(self, text: str) -> None:
        self.errors.append(text)

    def warn(self, text: str) -> None:
        self.warnings.append(text)


def _strip_private(facts: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in facts.items() if not k.startswith("_")}


def _word(name: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![\w]){re.escape(name)}(?![\w])")


def _compare(report: Report, label: str, expected: Any, actual: Any) -> None:
    if expected != actual:
        report.error(f"{label}: Inventar {json.dumps(expected, ensure_ascii=False)} "
                     f"!= Quelle {json.dumps(actual, ensure_ascii=False)}")


def check(root: Path) -> tuple[Report, dict[str, Any]]:
    report = Report()
    src = root / "src" / PACKAGE
    inventory = json.loads((root / INVENTORY).read_text(encoding="utf-8"))
    tests = {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
             for p in sorted((root / "tests").glob("test_*.py"))}

    module_paths = {f"{PACKAGE}.{p.stem}": p for p in sorted(src.glob("*.py")) if p.stem != "__init__"}
    facts = {module: _module_facts(path) for module, path in module_paths.items()}

    # 1. exports
    exported, origin = _init_exports(src / "__init__.py")
    symbols = inventory["symbols"]
    inv_exported = sorted(s["name"] for s in symbols if s.get("exported"))
    _compare(report, "__all__", inv_exported, sorted(exported))
    if len(exported) != len(set(exported)):
        report.error("__all__ enthält Duplikate")

    coverage: dict[str, Any] = {"symbols": {}, "members_total": 0, "members_tested": 0}
    doc_cache: dict[Path, str] = {}

    def doc_text(rel: str) -> str | None:
        path = root / "docs" / "reference" / rel.split("#", 1)[0]
        if not path.is_file():
            return None
        if path not in doc_cache:
            doc_cache[path] = path.read_text(encoding="utf-8")
        return doc_cache[path]

    def doc_anchor_ok(ref: str) -> bool:
        file_part, _, anchor = ref.partition("#")
        path = root / "docs" / "reference" / file_part
        return path.is_file() and (not anchor or anchor in _anchors(path))

    def tests_mentioning(name: str, *, attribute: bool = False) -> list[str]:
        pattern = re.compile(rf"\.{re.escape(name)}\b") if attribute else _word(name)
        return [path for path, text in tests.items() if pattern.search(text)]

    # 2. symbols
    for entry in symbols:
        name, module = entry["name"], entry["module"]
        label = f"{module}.{name}"
        if entry.get("exported") and origin.get(name) != module:
            report.error(f"{name}: Herkunft laut __init__ {origin.get(name)!r}, Inventar {module!r}")
        fact = facts.get(module, {}).get(name)
        if fact is None:
            report.error(f"{label}: in der Quelle nicht gefunden")
            continue
        _compare(report, f"{label} kind", entry["kind"], fact["kind"])
        if fact["kind"] == "function":
            _compare(report, f"{label} params", entry.get("params"), fact["params"])
            _compare(report, f"{label} returns", entry.get("returns"), fact["returns"])
        elif fact["kind"] == "constant":
            if "value" in entry:
                _compare(report, f"{label} value", entry["value"], fact["value"])
            _compare(report, f"{label} annotation", entry.get("annotation"), fact["annotation"])
            if "presets" in entry:
                _compare(report, f"{label} presets", entry["presets"], _presets(fact["_node"]))
        elif fact["kind"] == "class":
            _compare(report, f"{label} bases", entry.get("bases", []), fact["bases"])
            _compare(report, f"{label} dataclass", entry.get("dataclass", False), fact["dataclass"])
            inv_members = entry.get("members", {})
            _compare(report, f"{label} Mitglieder", sorted(inv_members), sorted(fact["members"]))
            for member, member_fact in fact["members"].items():
                if member in inv_members:
                    inv = {k: v for k, v in inv_members[member].items() if k not in ("test_gap", "note")}
                    _compare(report, f"{label}.{member}", inv, member_fact)
        # 6. documentation anchor and member mentions
        doc = entry.get("doc")
        if entry.get("exported") and not doc:
            report.error(f"{label}: kein Referenzabschnitt ('doc') angegeben")
        if doc:
            if not doc_anchor_ok(doc):
                report.error(f"{label}: Referenzanker {doc!r} existiert nicht")
            text = doc_text(doc) or ""
            if not _word(name).search(text):
                report.error(f"{label}: Name kommt in {doc} nicht vor")
            for member in entry.get("members", {}):
                if not _word(member).search(text):
                    report.error(f"{label}.{member}: in {doc.split('#')[0]} nicht dokumentiert")
        # 7. test evidence
        if entry.get("exported"):
            found = tests_mentioning(name)
            gap = entry.get("test_gap")
            record: dict[str, Any] = {"tests": found, "members_without_tests": []}
            if not found and not gap:
                report.error(f"{label}: kein Test erwähnt das Symbol und kein 'test_gap' dokumentiert")
            if found and gap:
                report.error(f"{label}: 'test_gap' dokumentiert, aber erwähnt in {found}")
            for member, inv in entry.get("members", {}).items():
                if member in PROTOCOL_DUNDERS or member == "__init__":
                    continue
                coverage["members_total"] += 1
                member_found = tests_mentioning(member, attribute=inv.get("kind") != "field") or \
                    tests_mentioning(member)
                if member_found and not inv.get("test_gap"):
                    coverage["members_tested"] += 1
                elif not member_found and not inv.get("test_gap"):
                    report.error(f"{label}.{member}: kein Testbeleg und kein 'test_gap' dokumentiert")
                elif member_found and inv.get("test_gap"):
                    report.error(f"{label}.{member}: 'test_gap' dokumentiert, aber erwähnt in {member_found}")
                else:
                    record["members_without_tests"].append(member)
            coverage["symbols"][name] = record

    # 3. module-level names that are neither exported nor classified
    classified = {(s["module"], s["name"]) for s in symbols}
    sub = inventory.get("submodule_names", {})
    for module, module_facts in sorted(facts.items()):
        for name in sorted(module_facts):
            if name.startswith("_") or (module, name) in classified:
                continue
            if module.endswith("._version") and name == "__version__":
                continue
            entry = sub.get(f"{module}.{name}")
            if entry is None:
                report.error(f"{module}.{name}: öffentlicher Modulname weder exportiert noch in submodule_names")
            elif entry.get("status") not in ("submodule", "internal"):
                report.error(f"{module}.{name}: ungültiger Status {entry.get('status')!r}")
            elif not entry.get("doc") or not doc_anchor_ok(entry["doc"]):
                report.error(f"{module}.{name}: Referenzanker {entry.get('doc')!r} fehlt oder existiert nicht")
            elif not _word(name).search(doc_text(entry["doc"]) or ""):
                report.error(f"{module}.{name}: Name kommt in {entry['doc']} nicht vor")
    for qualified in sorted(sub):
        module, _, name = qualified.rpartition(".")
        if name not in facts.get(module, {}):
            report.error(f"submodule_names: {qualified} existiert nicht in der Quelle")

    # 4. formats
    fmt = inventory["formats"]["graphic_set_manifest"]
    gs = facts[f"{PACKAGE}.graphic_set"]
    for const in ("MANIFEST_FILE", "MANIFEST_FORMAT", "MANIFEST_FORMAT_VERSION", "LAYERS",
                  "DEFAULT_SAFETY_MARGIN", "MAX_SAFETY_MARGIN"):
        _compare(report, f"Manifest {const}", fmt["constants"][const], gs[const]["value"])
    manifest_path = src / "resources" / "default" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    _compare(report, "Manifest Schlüssel (Standardset)", sorted(fmt["keys_in_default_set"]), sorted(manifest))
    known = set(fmt["read_keys"]) | set(fmt["ignored_keys"])
    for key in manifest:
        if key not in known:
            report.error(f"Manifest-Schlüssel {key!r} weder als gelesen noch als ignoriert dokumentiert")
    gs_text = (src / "graphic_set.py").read_text(encoding="utf-8")
    for key in fmt["read_keys"]:
        if f'"{key}"' not in gs_text:
            report.error(f"Manifest-Schlüssel {key!r} wird in graphic_set.py nicht gelesen")
    for key in fmt["ignored_keys"]:
        if f'"{key}"' in gs_text:
            report.error(f"Manifest-Schlüssel {key!r} als ignoriert dokumentiert, wird aber gelesen")
    default_files = sorted(p.name for p in (src / "resources" / "default").iterdir() if p.is_file())
    _compare(report, "Dateien des Standardsets", fmt["default_set_files"], default_files)

    # 5. test lab CLI and console script
    lab = inventory["testlab"]
    _compare(report, "Testlabor-Optionen", lab["cli_options"], _cli_options(src / "testlab" / "__main__.py"))
    _compare(report, "Konsolenskripte", lab["console_scripts"], _console_scripts(root / "pyproject.toml"))

    # 8. links
    pending = set(inventory.get("pending_link_targets", []))
    for doc_dir in DOC_DIRS:
        for md in sorted((root / doc_dir).rglob("*.md")):
            rel_md = md.relative_to(root).as_posix()
            for lineno, target in _links(md):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target):
                    report.error(f"{rel_md}:{lineno}: externer Link {target!r} (nur relative Links erlaubt)")
                    continue
                file_part, _, anchor = target.partition("#")
                path = (md.parent / file_part).resolve() if file_part else md
                try:
                    rel_target = path.relative_to(root.resolve()).as_posix()
                except ValueError:
                    report.error(f"{rel_md}:{lineno}: Link verlässt das Repository: {target!r}")
                    continue
                if not path.exists():
                    if rel_target in pending:
                        report.warn(f"{rel_md}:{lineno}: Ziel {rel_target} fehlt noch (anderes AP)")
                    else:
                        report.error(f"{rel_md}:{lineno}: Linkziel fehlt: {target!r}")
                    continue
                if anchor and path.suffix == ".md" and anchor not in _anchors(path):
                    report.error(f"{rel_md}:{lineno}: Anker #{anchor} fehlt in {rel_target}")

    total = len(coverage["symbols"])
    tested = sum(1 for r in coverage["symbols"].values() if r["tests"])
    coverage["summary"] = {
        "exported_symbols": len(exported),
        "documented_exported_symbols": sum(1 for s in symbols if s.get("exported") and s.get("doc")),
        "exported_symbols_with_test_evidence": tested,
        "exported_symbols_checked": total,
        "public_members": coverage["members_total"],
        "public_members_with_test_evidence": coverage["members_tested"],
        "submodule_names_classified": len(sub),
    }
    return report, coverage


def skeleton(root: Path) -> dict[str, Any]:
    src = root / "src" / PACKAGE
    exported, origin = _init_exports(src / "__init__.py")
    out = {}
    for name in sorted(exported):
        module = origin.get(name, "")
        path = src / (module.rsplit(".", 1)[-1] + ".py")
        fact = _module_facts(path).get(name, {})
        out[name] = {"module": module, **_strip_private(fact)}
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--strict", action="store_true", help="Warnungen als Fehler werten")
    parser.add_argument("--json", action="store_true", help="Abdeckungsbericht als JSON ausgeben")
    parser.add_argument("--skeleton", action="store_true", help="in src/ gefundene Exporte ausgeben")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.skeleton:
            print(json.dumps(skeleton(root), indent=2, ensure_ascii=False, sort_keys=True))
            return 0
        report, coverage = check(root)
    except (OSError, ValueError, KeyError, SyntaxError) as exc:
        print(f"FEHLER: Eingaben nicht lesbar: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"errors": report.errors, "warnings": report.warnings, "coverage": coverage},
                         indent=2, ensure_ascii=False, sort_keys=True))
    else:
        for text in report.errors:
            print(f"FEHLER  {text}")
        for text in report.warnings:
            print(f"WARNUNG {text}")
        s = coverage["summary"]
        print(f"Exporte: {s['exported_symbols']}, dokumentiert: {s['documented_exported_symbols']}, "
              f"mit Testbeleg: {s['exported_symbols_with_test_evidence']}/{s['exported_symbols_checked']}; "
              f"öffentliche Mitglieder mit Testbeleg: {s['public_members_with_test_evidence']}/"
              f"{s['public_members']}; klassifizierte Submodulnamen: {s['submodule_names_classified']}")
        gaps = {n: r["members_without_tests"] for n, r in sorted(coverage["symbols"].items())
                if r["members_without_tests"] or not r["tests"]}
        for name, members in gaps.items():
            what = ", ".join(members) if members else "(Symbol selbst)"
            print(f"LÜCKE   {name}: ohne Testbeleg (dokumentiert): {what}")
    failed = bool(report.errors) or (args.strict and bool(report.warnings))
    if not args.json:
        print("ERGEBNIS:", "FEHLER" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
