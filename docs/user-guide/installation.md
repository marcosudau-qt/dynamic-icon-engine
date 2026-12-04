# Installation

## Voraussetzungen

| | |
|---|---|
| Python | 3.12 oder neuer (`requires-python >= 3.12`); geprüft mit 3.12 |
| Qt-Bindung | PySide6 `>= 6.8, < 7` – wird automatisch mitinstalliert |
| Weitere Abhängigkeiten | keine (nur Standardbibliothek) |
| Plattform | entwickelt und geprüft unter Windows; andere Plattformen nicht gesondert geprüft |

## Aktuell: lokale Installation

Version 0.2.1 ist **noch nicht auf PyPI** veröffentlicht. Installiert wird deshalb aus dem
Quellverzeichnis (dem Ordner mit `pyproject.toml`) oder aus einem lokal gebauten Wheel – immer
in eine eigene virtuelle Umgebung.

Windows (PowerShell), im Quellverzeichnis:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install .
```

Linux/macOS (nicht gesondert geprüft):

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install .
```

Aus einem vorhandenen Wheel:

```powershell
.venv\Scripts\python.exe -m pip install pfad\zu\dynamic_icon_engine-0.2.1-py3-none-any.whl
```

Wie ein Wheel gebaut wird, beschreibt das [Entwicklerhandbuch](../developer-guide/index.md).

Für die Arbeit in einem eigenen Projekt kann die Abhängigkeit auf das lokale Verzeichnis oder
Wheel zeigen, z. B. in einer `requirements.txt`:
`dynamic-icon-engine @ file:///C:/pfad/zu/dynamic_icon_engine-0.2.1-py3-none-any.whl`.

## Später: Installation von PyPI

Erst **nach** einer freigegebenen Veröffentlichung wird die Installation so möglich sein:

```powershell
python -m pip install dynamic-icon-engine
```

Bis dahin schlägt dieser Befehl fehl bzw. findet kein passendes Paket.

## Installation prüfen

```powershell
.venv\Scripts\python.exe -c "import dynamic_icon_engine as e; print(e.__version__)"
```

Erwartete Ausgabe: `0.2.1`.

Ohne Fenster lässt sich prüfen, ob auch das mitgelieferte Grafikset gefunden wird:

```powershell
.venv\Scripts\python.exe -c "from dynamic_icon_engine import GraphicSet; print(GraphicSet.load_default().name)"
```

Erwartete Ausgabe: `default`. Meldet Python stattdessen einen `GraphicSetError` mit
„Datei nicht gefunden“, fehlen die Ressourcendateien (siehe [Fehlersuche](fehlersuche.md)).

Das Testlabor startet als sichtbarer Funktionstest:

```powershell
.venv\Scripts\dynamic-icon-testlab.exe
# gleichwertig:
.venv\Scripts\python.exe -m dynamic_icon_engine.testlab
```

## Beispiele ausführen

Die Beispiele liegen im Quellverzeichnis unter `examples/` und gehören nicht zum installierten
Paket. Nach der Installation aus dem Projektverzeichnis starten:

```powershell
.venv\Scripts\python.exe examples\quickstart.py
.venv\Scripts\python.exe examples\quickstart.py --quit-after-ms 3000   # beendet sich selbst
```

## Deinstallation

```powershell
.venv\Scripts\python.exe -m pip uninstall dynamic-icon-engine
```

Weiter mit [Erste Schritte](erste-schritte.md).
