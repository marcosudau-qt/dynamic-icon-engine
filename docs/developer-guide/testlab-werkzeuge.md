# Testlabor, Tests und Werkzeuge

Zurück zum [Leitfaden](index.md) · Referenz: [Testlabor](../reference/testlab.md) ·
Prüfskript: [Referenzübersicht](../reference/index.md#prüfskript)

Dieses Kapitel grenzt die Demo vom Kern ab, beschreibt die Testsuite und die
Entwicklerwerkzeuge. Es ist eine Arbeitsanleitung für Wartung und Prüfung, keine API-Zusage.

## Abgrenzung: Demo, nicht Kern

`dynamic_icon_engine.testlab` liegt im Wheel, ist aber **kein** Teil des Kerns:

- Der Kern importiert das Testlabor nie (`test_core_imports_only_stdlib_pyside6_and_itself`).
- Das Testlabor nutzt `QtWidgets`; der Kern nicht.
- Es enthält Host-Referenzdaten (Farbkandidaten, Testfallnamen, Kontrastvorschläge), die nicht
  final sind und nicht als API gelten.
- Seine Klassen und Funktionen (`TestLabWindow`, `ColorField`, `ComparisonView`,
  `palette.CANDIDATES`, `palette.TEST_CASES`, `palette.contrast_ratio`, …) haben die Stufe
  `demo` und können sich jederzeit ändern.

Die vollständige Oberfläche und die Kommandozeilenoptionen stehen in der
[Testlabor-Referenz](../reference/testlab.md); hier geht es um den praktischen Umgang.

## Starten

| Weg | Befehl | Voraussetzung |
|---|---|---|
| Modul | `python -m dynamic_icon_engine.testlab` | installiertes Paket oder `PYTHONPATH=src` |
| Konsolenskript | `dynamic-icon-testlab` | installiertes Wheel (`pyproject.toml`) |
| Quellbaum (Windows) | `start_testlab.bat` | `.venv` im Projektwurzelverzeichnis; setzt `PYTHONPATH=src` |

Optionen: `--color-scheme {system,light,dark}` (Default `system`), `--smoke`,
`--screenshot <verzeichnis>` und `--duration-ms <ganzzahl>` (Default `250`). `--screenshot` und
`--duration-ms` wirken nur mit `--smoke`.

### Smoke-Modus

`--smoke` führt alle 13 Referenzfälle aus `palette.TEST_CASES` aus, prüft jeweils, ob der
Controller das Erscheinungsbild übernommen hat, startet danach eine eigene Animation
(`CUSTOM_NAME`) und schließt das Fenster. Geprüft wird außerdem, dass der Controller nach dem
Schließen entsorgt ist und keine Animation mehr läuft. Exitcode `0` = OK, `1` = Fehler;
Fehler werden als `SMOKE-FEHLER:` auf `stderr` ausgegeben.

Mit `--screenshot` werden Aufnahmen der Fälle 0, 3 und 12 sowie der Vergleichsansicht
gespeichert. Der Lauf braucht eine funktionierende Qt-Plattform; headless eignet sich
`QT_QPA_PLATFORM=offscreen`.

### Oberfläche (Kurzüberblick)

- Tab **Vorschau**: Testfall laden, `background_color`/`symbol_color` als Farbfelder,
  `symbol_ext`, Animationsauswahl, Animationsparameter für eine eigene Definition
  (`custom`), Replay/Stop, optionales Fenstericon und ein temporärer Tray-Test.
- Tab **Vergleich Farbkombinationen**: alle Referenzfälle nebeneinander auf hellem und dunklem
  Umfeld, inklusive Deckkraft-Minimum.
- Das Testlabor begrenzt `period_ms` auf `200 … 20000`; die Engine selbst erlaubt jede positive
  Ganzzahl. Diese Grenze ist eine Demo-Entscheidung gegen schnelle Stroboskope.
- `closeEvent` entfernt ein temporäres Tray-Icon und ruft `controller.dispose()` auf.

## Testsuite

Die Suite liegt in `tests/`, nutzt `pytest` und ist im Standardlauf headless:

```powershell
py -3.12 -m pytest
$env:DIE_TEST_NATIVE = "1"; py -3.12 -m pytest   # nativer Windows-Qt-Plugin statt offscreen
```

`tests/conftest.py` setzt `QT_QPA_PLATFORM=offscreen`, solange `DIE_TEST_NATIVE` nicht `1` ist.
`pyproject.toml` setzt `testpaths = ["tests"]` und `pythonpath = ["src"]`; eine Installation ist
für den Quellbaum-Test nicht nötig. Eine `QApplication` wird als Session-Fixture bereitgestellt;
`FakeClock` macht Animationen deterministisch.

| Datei | Schwerpunkt |
|---|---|
| `test_appearance.py` | Feldvertrag, Farbnormalisierung, ungültige Farben ohne Ersatz |
| `test_animation.py` | Definitionsregeln, Kurven, Grenzen, endliche Läufe, Presets, Registry |
| `test_graphic_set.py` | Laden, Manifestfehler, Geometrie, Sicherheitsabstand, Freistellmaske |
| `test_renderer.py` | Pixelvertrag, Alpha, Cache, Größen, HiDPI, Thread-Guard |
| `test_circle_profile.py` | Kreisprofil, Kontur, Transparenz, Thread-Guard ohne GUI-App |
| `test_controller.py` | Signale, Timer, Identität, Replay, Dispose, Reentrancy, Threads |
| `test_neutrality.py` | Importregeln, QtWidgets-Freiheit, Host-Begriffsfreiheit |
| `test_testlab.py` | Referenztabelle und Fensterlauf ohne echten Tray |

Die Tests belegen Verhalten, keine Vollständigkeit. Der Referenzprüfer zählt nur textuelle
Erwähnungen; die verbleibenden Lücken stehen in
[Offene Verträge](offene-vertraege.md#nicht-belegte-verträge-und-testlücken).

## Werkzeuge

Alle Werkzeuge liegen unter `tools/` und sind **nicht** Teil des Wheels.

### `derive_default_graphic_set.py`

Erzeugt das mitgelieferte Grafikset aus den Originalen. Ablauf, Parameter und die Warnung, dass
es `*.png` im Zielverzeichnis ersetzt, stehen in
[Grafikset und Provenienz](grafikset-provenienz.md#ableitungswerkzeug). Es benötigt die
privaten Originale (Pfad über `--source-dir`/`--source-symbol`/`--source-ext`) und eine
Qt-Umgebung; in der vorliegenden Arbeitskopie fehlen die Originale.

### `make_visual_evidence.py`

Erzeugt visuelle Nachweise: alle Referenzkombinationen in echter Größe und vergrößert,
Einzelicons, Animationskurven als PNG/CSV, eine WCAG-Luminanztabelle und Renderzeiten. Das
Standardziel ist ein lokales, nicht versioniertes Arbeitsverzeichnis; ein anderes Ziel kann als
Argument übergeben werden. Das Werkzeug braucht `QGuiApplication` (offscreen genügt) und
schreibt nur Dateien, keine Engine-Zustände.

Wichtig: Die Kontrasttabelle ist ein **Luminanz**maß (WCAG 1 … 21). Sie sagt nichts über
Farbtonunterschiede oder Farbfehlsichtigkeit; das Testlabor und die Engine treffen dazu keine
Aussage.

### `compare_circle.py`

Vergleicht das Kreisprofil mit einer unabhängigen Qt-Referenzzeichnung bei 16/20/24/32 px, mit
und ohne Kontur, und prüft per `assert` exakte Gleichheit der Bilder. Es ist ein
Entwicklerwerkzeug für Pixelregressionen, kein Test der Suite; es benötigt `QApplication` und
gibt die Qt-Plattform aus.

### `frozen_smoke/frozen_smoke.py`

Prüft die Engine und ihre Ressourcen in einem PyInstaller-Build: Standardgrafikset laden,
Animation mit sieben Frames, alle acht Icon-Größen, Kreisprofil-Alpha und Transparenz. Der
Docstring nennt die Build- und Startbefehle (Wheel und PyInstaller in einer eigenen venv,
`--collect-data dynamic_icon_engine`). Der Lauf ist manuell und nicht Teil von `pytest`; ohne
gebautes Executable ist er nicht belegbar.

## Referenzprüfung

[`docs/reference/tools/check_reference.py`](../reference/tools/check_reference.py) prüft die
Referenz deterministisch gegen `src/` und `tests/`, ohne die Engine zu importieren. Nur
Standardbibliothek (`ast`, `json`), also ohne PySide6 und ohne Grafikumgebung lauffähig.

```powershell
py -3.12 docs/reference/tools/check_reference.py            # Bericht, Exitcode 0/1
py -3.12 docs/reference/tools/check_reference.py --strict   # Warnungen zählen als Fehler
py -3.12 docs/reference/tools/check_reference.py --json     # maschinenlesbarer Bericht
py -3.12 docs/reference/tools/check_reference.py --skeleton # Exporte aus src/ ausgeben
```

Exitcodes: `0` konsistent, `1` Abweichung, `2` Eingabe-/Aufruffehler. Geprüft werden `__all__`,
Signaturen, Defaults, Konstanten, Dataclass-Felder, Methoden/Eigenschaften/Signale, Presets,
Manifestschlüssel, Testlabor-CLI, Anker und relative Links sowie der Testbeleg. Grenzen und
Pflegehinweise stehen in der [Referenzübersicht](../reference/index.md#prüfskript).

Der Lauf auf diesem Stand meldet 28 Exporte (alle dokumentiert), 18/28 mit namentlichem
Testbeleg, 49/52 öffentliche Mitglieder mit Testbeleg und 16 klassifizierte Submodulnamen. Die
verbleibenden Lücken sind im Inventar begründet und keine Fehler des Prüfers.

## Was hier nicht geprüft wird

- echtes Tray-Verhalten und Windows-Taskleisten-Skalierung (Host/Betriebssystem);
- Farbwahrnehmung und Farbfehlsichtigkeit;
- Reproduzierbarkeit der Grafik-Provenienz ohne die Originale;
- ein vollständiger Paketbau oder eine Veröffentlichung (separate Freigabe);
- Last, Parallelität und Thread-Sicherheit von `GraphicSet`/`AnimationRegistry`.
