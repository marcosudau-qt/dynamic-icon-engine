# Mitwirken an der Dynamic Icon Engine

Danke für das Interesse. Diese Datei beschreibt, wie das Projekt lokal entwickelt, geprüft
und gebaut wird.

> **Stand:** Das Projekt ist noch nicht veröffentlicht. Es steht unter der MIT-Lizenz
> (siehe [LICENSE](LICENSE)); Beiträge werden unter dieser Lizenz angenommen. Die
> tatsächliche Veröffentlichung bleibt ein separater manueller Schritt.

## Voraussetzungen

- Python 3.12 oder neuer
- `PySide6>=6.8,<7` (einzige Laufzeitabhängigkeit)
- Für Tests: `pytest>=8` (Extra `test`)

## Entwicklungsumgebung

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[test]"
```

Unter Linux/macOS entsprechend `python3.12 -m venv .venv` und `.venv/bin/python`.

## Tests

```powershell
.venv\Scripts\python.exe -m pytest                                   # headless (offscreen)
$env:DIE_TEST_NATIVE = "1"; .venv\Scripts\python.exe -m pytest      # native Qt-Plattform
```

Die Tests laufen standardmäßig mit `QT_QPA_PLATFORM=offscreen` und brauchen weder Tray noch
Bildschirm. Das Testlabor startet mit `dynamic-icon-testlab` bzw.
`python -m dynamic_icon_engine.testlab`; `--smoke` läuft alle Referenzfälle ohne Eingriff ab.

## Paket bauen

```powershell
.venv\Scripts\python.exe -m pip install build twine
.venv\Scripts\python.exe -m build
.venv\Scripts\python.exe -m twine check dist/*
```

Das Wheel enthält genau das Paket `dynamic_icon_engine` mit den Ressourcen unter
`resources/default/` (15 PNG-Masken und `manifest.json`) sowie `LICENSE`. Das sdist enthält
zusätzlich Doku, Beispiele, Tests und die benötigten `scripts/` und `tools/`; private
Originale und Arbeitsakten bleiben ausgeschlossen.

## Regeln für Änderungen

- **Neutraler Kern:** Die Module direkt unter `dynamic_icon_engine/` kennen keine
  Fachbegriffe eines Hosts und importieren nur die Standardbibliothek und PySide6, aber
  kein `QtWidgets`. `tests/test_neutrality.py` prüft das. Das Testlabor
  (`dynamic_icon_engine.testlab`) ist Demo und gehört nicht zum Kern.
- **Keine neuen Laufzeitabhängigkeiten** ohne vorherige Abstimmung.
- **Öffentliche API** (siehe README) nur mit Eintrag im `CHANGELOG.md` ändern; inkompatible
  Änderungen erfordern eine neue Hauptversion nach Semantic Versioning.
- **Version** nur in `src/dynamic_icon_engine/_version.py` ändern; `pyproject.toml` liest sie
  von dort.
- **Grafikressourcen** unter `resources/default/` werden nicht von Hand bearbeitet. Eigene
  Grafiksets lassen sich über `GraphicSet.load(...)` einbinden, ohne das Standardset zu
  ändern.
- Jede Verhaltensänderung braucht einen Test; vor dem Einreichen muss `pytest` grün sein.
- Keine Zugangsdaten, persönlichen Daten oder lokalen Pfade in Code, Tests oder Commits.

## Sicherheitslücken

Sicherheitsrelevante Funde bitte nicht als öffentliches Issue melden, sondern wie in
[SECURITY.md](SECURITY.md) beschrieben.
