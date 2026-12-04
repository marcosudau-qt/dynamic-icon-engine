"""The engine core must stay free of host/domain terminology and dependencies."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import dynamic_icon_engine

PACKAGE = Path(dynamic_icon_engine.__file__).parent
CORE_MODULES = sorted(p for p in PACKAGE.glob("*.py"))

FORBIDDEN = re.compile(
    r"micro|mikro|\bmic\b|mute|record|aufnahme|activation|aktivier|wake|hotkey|server|"
    r"reconnect|connection|verbindung|feedback|voice|\bstt\b|speech|sprach|fatal|priorit",
    re.IGNORECASE,
)


def test_core_modules_exist():
    names = {p.name for p in CORE_MODULES}
    assert {"appearance.py", "animation.py", "graphic_set.py", "renderer.py", "controller.py"} <= names


def test_core_has_no_domain_terms():
    hits = []
    for path in CORE_MODULES:
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if FORBIDDEN.search(line):
                hits.append(f"{path.name}:{lineno}: {line.strip()}")
    assert hits == []


def test_bundled_manifest_and_resource_names_have_no_domain_terms():
    import json
    manifest = PACKAGE / "resources" / "default" / "manifest.json"
    text = manifest.read_text(encoding="utf-8")
    assert FORBIDDEN.search(text) is None, FORBIDDEN.findall(text)
    data = json.loads(text)
    names = [manifest.name, *sorted(p.name for p in manifest.parent.glob("*.png"))]
    assert not [name for name in names if FORBIDDEN.search(name)]


def test_core_imports_only_stdlib_pyside6_and_itself():
    allowed_roots = {"PySide6", "__future__", "dataclasses", "re", "math", "time", "json", "os", "collections",
                     "importlib", "pathlib", "typing", "types"}
    for path in CORE_MODULES:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                if node.level:  # relative import inside the package
                    assert not (node.module or "").startswith("testlab"), path
                    continue
                roots = {(node.module or "").split(".")[0]}
            else:
                continue
            assert roots <= allowed_roots, f"{path.name}: {roots - allowed_roots}"
    # QtWidgets is not needed by the core
    for path in CORE_MODULES:
        assert "QtWidgets" not in path.read_text(encoding="utf-8"), path.name


def test_no_domain_presets_in_core():
    from dynamic_icon_engine import AnimationRegistry

    assert set(AnimationRegistry().names()) == {"none", "pulse_slow", "blink_fast", "blink_triple"}
