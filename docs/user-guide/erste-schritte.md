# Erste Schritte

Dieses Kapitel baut den Schnellstart aus dem README Schritt für Schritt auf. Das vollständige
Programm steht in [examples/quickstart.py](../../examples/quickstart.py).

## 1. Die Anwendung erzeugen

```python
import sys
from PySide6.QtWidgets import QApplication

app = QApplication(sys.argv)
```

Die Engine erzeugt **keine** `QApplication` und beendet sie auch nicht. Sie muss bestehen,
bevor ein `IconController` erzeugt oder `IconRenderer.render_icon()` aufgerufen wird. Eine
`QGuiApplication` genügt für den Controller; für `QSystemTrayIcon` und Widgets ist eine
`QApplication` nötig.

## 2. Den Controller erzeugen

```python
from dynamic_icon_engine import IconController

controller = IconController(parent=window)
```

- Erzeugen und benutzen Sie den Controller **im GUI-Thread** (dem Thread der Anwendung).
  Aufrufe aus anderen Threads lehnt er mit `RuntimeError` ab.
- Ohne weitere Argumente verwendet er das mitgelieferte Standard-Grafikset und die
  Standard-Animationen. Eigene Grafiksets, das Kreisprofil oder eine eigene Animationsliste
  werden über die Argumente `graphic_set`, `renderer` und `registry` übergeben (siehe
  [Grafiksets](grafiksets.md), [Aussehen festlegen](darstellung.md), [Animationen](animationen.md)).
- `parent` ist optional. Mit einem Elternobjekt wird der Controller zusammen mit diesem
  aufgeräumt.

## 3. Das Signal verbinden

```python
controller.iconChanged.connect(window.setWindowIcon)
controller.iconChanged.connect(tray.setIcon)
```

`iconChanged(QIcon)` wird **synchron** bei jeder sichtbaren Änderung gesendet: beim ersten
Aussehen, bei jedem Wechsel und bei jedem Animationsschritt. Ein Signal kann beliebig viele
Empfänger haben. Das aktuelle Icon ist zusätzlich jederzeit über `controller.icon()` abrufbar
(vor dem ersten Aussehen ein leeres `QIcon`).

Verbinden Sie das Signal **vor** dem ersten `set_appearance(...)`, sonst verpassen die Empfänger
das erste Icon. Alternativ nach dem Verbinden einmal `tray.setIcon(controller.icon())` aufrufen.

## 4. Das Aussehen setzen

```python
from dynamic_icon_engine import IconAppearance

controller.set_appearance(IconAppearance("#103C85", "#FFFFFF"))                  # statisch
controller.set_appearance(IconAppearance("#FFDD32", "#202020", animation="pulse_slow"))
```

`set_appearance` gibt `True` zurück, wenn sich etwas geändert hat, und `False`, wenn das
gleiche (normalisierte) Aussehen erneut gesetzt wird. Ein neues Aussehen ersetzt das alte
sofort, eine laufende Animation wird dabei beendet. Ungültige Eingaben lösen
`InvalidAppearanceError` aus; der zuletzt gültige Zustand bleibt dann sichtbar.

Mehr zu Farben, Formen und Erweiterungsebene: [Aussehen festlegen](darstellung.md).

## 5. Aufräumen

```python
app.aboutToQuit.connect(controller.dispose)
```

`dispose()` stoppt den Timer, leert die Zwischenspeicher und unterdrückt alle weiteren Signale.
Der Aufruf ist idempotent. Danach liefern `set_appearance`, `replay` und `stop_animation`
nur noch `False`. Rufen Sie `dispose()` auf, bevor Sie einen Controller verwerfen – oder
spätestens beim Beenden der Anwendung.

## Das vollständige Programm

```python
import sys

from PySide6.QtWidgets import QApplication, QLabel, QSystemTrayIcon

from dynamic_icon_engine import IconAppearance, IconController

app = QApplication(sys.argv)
window = QLabel("Hallo Icon")
controller = IconController(parent=window)
controller.iconChanged.connect(window.setWindowIcon)

tray = QSystemTrayIcon(window)
controller.iconChanged.connect(tray.setIcon)

controller.set_appearance(IconAppearance("#103C85", "#FFFFFF", animation="pulse_slow"))
if QSystemTrayIcon.isSystemTrayAvailable():
    tray.show()

app.aboutToQuit.connect(controller.dispose)
window.show()
sys.exit(app.exec())
```

## Ohne Controller: ein statisches Icon

Wenn sich ein Icon selten ändert und nicht animiert wird, genügt der Renderer:

```python
from dynamic_icon_engine import IconAppearance, IconRenderer

renderer = IconRenderer()
window.setWindowIcon(renderer.render_icon(IconAppearance("#103C85", "#FFFFFF")))
```

Das Feld `animation` wertet der Renderer nicht aus. Siehe
[examples/static_icon.py](../../examples/static_icon.py).

Weiter mit [Aussehen festlegen](darstellung.md).
