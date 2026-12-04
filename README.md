# Dynamic Icon Engine

Kleine, eigenständige Python-/PySide6-Bibliothek für dynamische Icons – vor allem für
Tray-Icons, aber auch für Fenster- und andere `QIcon`-Verwendungen. Die Anwendung beschreibt
nur, **wie** das Icon aussehen soll (Hintergrundfarbe, Symbolfarbe, optionale Zusatzebene,
Animation). Die Engine rendert daraus `QIcon`s in allen üblichen Größen und liefert sie per
Qt-Signal aus.

*English summary: a small, neutral PySide6 library that renders tray and window icons from a
declarative appearance (background colour, symbol colour, optional extension layer, background
opacity animation) and publishes them via a Qt signal. The detailed documentation is in German.*

> **Status:** Version 0.2.1 ist ein lokal qualifizierter Veröffentlichungskandidat unter der
> MIT-Lizenz. Das Paket ist **noch nicht veröffentlicht** (nicht auf PyPI); die tatsächliche
> Veröffentlichung ist ein separater, ausdrücklich manueller Schritt.

## Funktionsumfang

- **Deklaratives Aussehen:** `IconAppearance(background_color, symbol_color, symbol_ext, animation)`
  mit strenger Farbprüfung (`#RRGGBB`) – keine stillen Ersatzfarben.
- **Zwei Formen:** klassisches vollflächiges Quadrat mit Symbol aus einem Grafikset oder
  `CircleProfile` (farbiger Kreis auf transparentem Grund, optional mit Kontur).
- **Animation der Hintergrunddeckkraft:** Presets (`pulse_slow`, `blink_fast`, `blink_triple`)
  und eigene `AnimationDefinition`s – weich (`smooth`) oder hart (`step`), endlos oder mit fester
  Wiederholungszahl. Das Symbol bleibt immer voll deckend.
- **Austauschbare Grafiksets:** Alpha-Masken für Symbol, optionale Erweiterungsebene und
  Freistellmaske; laden aus einem Verzeichnis mit `manifest.json` oder direkt aus `QImage`s.
  Ein eigenes, MIT-freigegebenes Standard-Grafikset des Projekturhebers ist enthalten
  (neutrale Alpha-Masken; die Originale bleiben privat).
- **Ein Controller pro Icon:** `IconController` mit genau einem Timer, Signal
  `iconChanged(QIcon)`, `animationFinished()`, `replay()`, `stop_animation()` und `dispose()`.
- **HiDPI-tauglich:** jedes `QIcon` enthält 16, 20, 24, 32, 48, 64, 128 und 256 px.
- **Testlabor** zum Ausprobieren von Farben und Animationen (`dynamic-icon-testlab`).
- Außer PySide6 nur die Standardbibliothek; der Kern importiert kein `QtWidgets`.

## Voraussetzungen

- Python **3.12** oder neuer (`requires-python >= 3.12`; geprüft mit Python 3.12).
- PySide6 `>= 6.8, < 7` (wird bei der Installation mitinstalliert).
- Für `IconController` und `render_icon()` eine `QGuiApplication` bzw. `QApplication`;
  für Tray-Icons `QApplication` (Qt Widgets).
- Entwickelt und geprüft unter Windows; andere Plattformen sind nicht gesondert geprüft.

## Installation

Das Paket ist **noch nicht auf PyPI** verfügbar. Bis zur Freigabe wird es lokal aus dem
Quellverzeichnis in eine eigene virtuelle Umgebung installiert (Windows, PowerShell):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install .
.venv\Scripts\python.exe -c "import dynamic_icon_engine as e; print(e.__version__)"
```

Ein bereits gebautes Wheel wird genauso installiert:
`.venv\Scripts\python.exe -m pip install dynamic_icon_engine-0.2.1-py3-none-any.whl`.
Erst nach einer Veröffentlichung wird `pip install dynamic-icon-engine` möglich sein.
Details, Linux/macOS-Befehle und Prüfung der Installation:
[docs/user-guide/installation.md](docs/user-guide/installation.md).

Paketname `dynamic-icon-engine`, Importname `dynamic_icon_engine`.

## Schnellstart

```python
import sys

from PySide6.QtWidgets import QApplication, QLabel, QSystemTrayIcon

from dynamic_icon_engine import IconAppearance, IconController

app = QApplication(sys.argv)                          # gehört der Anwendung
window = QLabel("Hallo Icon")
controller = IconController(parent=window)           # im GUI-Thread, nach QApplication
controller.iconChanged.connect(window.setWindowIcon)

tray = QSystemTrayIcon(window)                       # gehört der Anwendung
controller.iconChanged.connect(tray.setIcon)

controller.set_appearance(IconAppearance("#103C85", "#FFFFFF", animation="pulse_slow"))
if QSystemTrayIcon.isSystemTrayAvailable():
    tray.show()

app.aboutToQuit.connect(controller.dispose)          # danach kein Timer und kein Signal mehr
window.show()
sys.exit(app.exec())
```

Ein neuer Aufruf von `set_appearance(...)` wechselt das Aussehen sofort, z. B. statisch:
`controller.set_appearance(IconAppearance("#087A38", "#FFFFFF"))`. Die Engine erzeugt oder
beendet weder Anwendung noch Fenster oder Tray-Icon; sie liefert nur Icons.
Ausführliche Erklärung: [docs/user-guide/erste-schritte.md](docs/user-guide/erste-schritte.md).

## Beispiele

Alle Beispiele liegen in [examples/](examples/) und werden aus dem Projektverzeichnis mit
`python examples/<name>.py` gestartet (mit `--quit-after-ms N` beenden sie sich selbst).

| Beispiel | Zeigt |
|---|---|
| [quickstart.py](examples/quickstart.py) | Schnellstart: Fenster- und Tray-Icon mit Puls |
| [static_icon.py](examples/static_icon.py) | statisches Icon ohne Controller (`IconRenderer.render_icon`) |
| [pulse_animation.py](examples/pulse_animation.py) | endloser Puls, eigene Animation, `stop_animation()` |
| [finite_animation.py](examples/finite_animation.py) | endliche Animation, `animationFinished`, `replay()` |
| [circle_profile.py](examples/circle_profile.py) | `CircleProfile` im Vergleich zum klassischen Quadrat |
| [custom_graphic_set.py](examples/custom_graphic_set.py) | eigenes Grafikset aus `QImage`s und aus `manifest.json` |
| [tray_example.py](examples/tray_example.py) | Tray + Fenstericon, Wechsel und sauberes Beenden |
| [headless_render.py](examples/headless_render.py) | PNG-Ausgabe ohne Qt-Anwendung (`render_image`) |

![Kreisprofil und klassisches Quadrat in mehreren Größen und Deckkräften](docs/assets/user-guide/kreisprofil-und-quadrat.png)

## Testlabor

```powershell
.venv\Scripts\dynamic-icon-testlab.exe          # oder: python -m dynamic_icon_engine.testlab
```

Das Testlabor ist ein Demo- und Prüfwerkzeug, kein Teil des Engine-Kerns. Siehe
[docs/user-guide/testlabor.md](docs/user-guide/testlabor.md).

## Grenzen

- Die Engine kennt keine fachlichen Zustände. Welche Farbe oder Animation zu welchem Zustand
  gehört, entscheidet die Anwendung.
- Formen: vollflächiges Quadrat mit Grafikset oder Kreis (`CircleProfile`); kein Formeditor,
  keine abgerundeten Ecken. Im Kreisprofil wird kein Symbol gezeichnet.
- Animiert wird ausschließlich die Hintergrunddeckkraft. Außer `period_ms > 0` erzwingt die
  Engine keine Mindestperiode; schnelle Blinkfolgen (mehr als 3 Wechsel/s) sollten vermieden werden.
- Alle Qt-bezogenen Aufrufe nur im GUI-Thread.
- Wie Windows-Taskleiste und Alt-Tab Fenstericons darstellen und aktualisieren, bestimmt das
  Betriebssystem; dafür gibt die Engine keine Zusage.
- Farbkontraste sind reine Luminanzkontraste; eine Eignung für Farbfehlsichtige wird nicht zugesagt.

Mehr dazu: [docs/user-guide/fehlersuche.md](docs/user-guide/fehlersuche.md#grenzen).

## Dokumentation

- [Benutzerhandbuch](docs/user-guide/index.md) – Installation, Nutzung, Integration,
  typische Szenarien, Fehlersuche.
- [API-Referenz](docs/reference/index.md) – vollständige Beschreibung aller öffentlichen
  Klassen, Funktionen, Parameter und Fehler.
- [Entwicklerhandbuch](docs/developer-guide/index.md) – für die Arbeit am Projekt selbst
  (z. B. Tests und Build).

## Lizenz

MIT – siehe [LICENSE](LICENSE). Copyright (c) 2026 marcosudau-vps.

Die MIT-Freigabe umfasst den Code und die mitgelieferten, selbst gestalteten Grafikmasken.
Die Originalgrafiken bleiben privat und sind nicht Teil des Pakets; sie sind nicht als
gemeinfrei bezeichnet. Qt/PySide6 unterliegen weiterhin ihren eigenen Lizenzen. Details:
[docs/developer-guide/grafikset-provenienz.md](docs/developer-guide/grafikset-provenienz.md#herkunft-und-rechte).
