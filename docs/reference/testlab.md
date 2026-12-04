# Referenz: Testlabor (`testlab`) – Demo, keine API

Quelle: [`src/dynamic_icon_engine/testlab/`](../../src/dynamic_icon_engine/testlab/__init__.py) ·
Tests: [`tests/test_testlab.py`](../../tests/test_testlab.py) ·
Zurück zur [Übersicht](index.md)

`dynamic_icon_engine.testlab` ist ein eigenständiges PySide6-Fenster zur visuellen Prüfung.
Es liegt im Wheel, wird vom Kern aber **nicht** importiert (`test_core_imports_only_stdlib_pyside6_and_itself`)
und nutzt selbst nur die öffentliche API. Klassen und Funktionen des Testlabors
(`TestLabWindow`, `ColorField`, `ComparisonView`, `palette.CANDIDATES`, `palette.TEST_CASES`,
`palette.contrast_ratio` …) sind **kein** API-Vertrag (Status `demo`) und können sich jederzeit
ändern. Im Gegensatz zum Kern verwendet das Testlabor `QtWidgets` und enthält
Host-Referenzdaten (Farbkandidaten und Testfallnamen eines späteren Hosts), die nicht final sind.

## Start

| Weg | Befehl |
|---|---|
| Modul | `python -m dynamic_icon_engine.testlab` |
| Konsolenskript (aus `pyproject.toml`) | `dynamic-icon-testlab` → `dynamic_icon_engine.testlab.__main__:main` |
| Quellbaum unter Windows | `start_testlab.bat` (erwartet `.venv` im Projektwurzelverzeichnis, setzt `PYTHONPATH=src`) |

## Kommandozeilenoptionen

| Option | Typ / Werte | Default | Wirkung |
|---|---|---|---|
| `--color-scheme` | `system`, `light`, `dark` | `system` | Farbschema des Fensters (`QStyleHints.setColorScheme`) |
| `--smoke` | Schalter | aus | alle 13 Referenzfälle und eine eigene Animation durchlaufen, dann beenden; Exitcode `0` = OK, `1` = Fehler |
| `--screenshot` | Verzeichnis | – | nur mit `--smoke`: Fensteraufnahmen dorthin speichern |
| `--duration-ms` | Ganzzahl | `250` | nur mit `--smoke`: Verweildauer je Schritt |

Grenzen: Das Testlabor erlaubt Perioden erst ab 200 ms (die Engine selbst nur `> 0`). Der
optionale Tray-Test erzeugt ein temporäres `QSystemTrayIcon` und entfernt es beim Schließen.
