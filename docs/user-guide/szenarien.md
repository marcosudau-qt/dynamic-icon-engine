# Typische Szenarien

Die folgenden Rezepte setzen einen `controller` voraus, wie in
[Erste Schritte](erste-schritte.md) beschrieben. Zustandsnamen und Farben sind Beispiele – die
Engine kennt keine Zustände.

## Zustände der Anwendung auf Aussehen abbilden

Die Zuordnung gehört in die Anwendung, am einfachsten als Tabelle:

```python
from dynamic_icon_engine import IconAppearance

LOOKS = {
    "idle":     IconAppearance("#103C85", "#FFFFFF"),
    "busy":     IconAppearance("#FFDD32", "#202020", animation="pulse_slow"),
    "done":     IconAppearance("#087A38", "#FFFFFF", animation="blink_triple"),
    "disabled": IconAppearance("#C7CCD2", "#CE2028", symbol_ext=True),
}

def on_state_changed(state: str) -> None:
    controller.set_appearance(LOOKS[state])
```

Weil ein gleiches Aussehen nichts neu startet, darf `on_state_changed` ruhig mehrfach mit
demselben Zustand aufgerufen werden.

## „Beschäftigt“ anzeigen und wieder beenden

```python
controller.set_appearance(LOOKS["busy"])   # Puls startet
...                                       # Arbeit läuft
controller.set_appearance(LOOKS["idle"])   # Puls endet sofort, statisches Icon
```

Soll nur die Animation enden und das Aussehen bleiben, genügt `controller.stop_animation()`.

## Kurzer Hinweis, danach zurück

Eine endliche Animation endet von selbst mit voll deckendem Hintergrund. Soll danach ein
**anderes** Aussehen gelten, reagieren Sie auf `animationFinished`:

```python
def back_to_idle() -> None:
    if controller.appearance == controller.renderer.validate(LOOKS["done"]):
        controller.set_appearance(LOOKS["idle"])

controller.animationFinished.connect(back_to_idle)
controller.set_appearance(LOOKS["done"])
```

`controller.appearance` enthält die normalisierte Fassung; `renderer.validate(...)` liefert sie
für den Vergleich.

## Denselben Hinweis erneut auslösen

```python
if not controller.set_appearance(LOOKS["done"]):   # war schon gesetzt -> nichts passiert
    controller.replay()                            # bewusst noch einmal abspielen
```

## Aus- oder Stummschaltung mit der Erweiterungsebene

Mit `symbol_ext=True` blendet das Grafikset seine Erweiterungsebene ein (beim
Standard-Grafikset ein diagonaler Balken mit Kontrastspalt). Das ist eine zweite Aussage im
selben Symbol, ohne die Form zu wechseln:

```python
controller.set_appearance(IconAppearance("#C7CCD2", "#CE2028", symbol_ext=True))
```

## Schlichter Statuspunkt mit dem Kreisprofil

```python
from dynamic_icon_engine import CircleProfile, IconController, IconRenderer

dot = IconController(renderer=IconRenderer(profile=CircleProfile("#20242A")))
dot.iconChanged.connect(status_label_icon_setter)
dot.set_appearance(IconAppearance("#F4C542", "#FFFFFF", animation="pulse_slow"))
```

Die Symbolfarbe muss gültig sein, wird aber nicht gezeichnet.

## Eigene Animationsliste ohne Presets

```python
from dynamic_icon_engine import AnimationDefinition, AnimationRegistry, IconController

registry = AnimationRegistry(
    {"attention": AnimationDefinition(min_opacity=0.3, period_ms=1200, hold_max_ms=200)},
    include_generic_presets=False,
)
controller = IconController(registry=registry)
```

So stehen nur `"none"` und die eigenen Namen zur Verfügung; Tippfehler fallen sofort als
`InvalidAppearanceError` auf.

## Icons als Dateien erzeugen

Für Vorschaubilder, Dokumentation oder automatische Prüfungen rendert `render_image` ohne
Qt-Anwendung und ohne Bildschirm:

```python
from dynamic_icon_engine import IconAppearance, IconRenderer

image = IconRenderer().render_image(IconAppearance("#103C85", "#FFFFFF"), 32)
image.save("icon_32.png")
```

Siehe [examples/headless_render.py](../../examples/headless_render.py).

## Farben für helle und dunkle Taskleisten prüfen

Ein Icon muss auf hellem und dunklem Untergrund erkennbar sein – auch im tiefsten Punkt einer
Animation. Das [Testlabor](testlabor.md) zeigt das aktuelle Icon in Originalgröße auf hellem
und dunklem Untergrund; seine Vergleichsansicht nennt für die vordefinierten Kombinationen
zusätzlich den Luminanzkontrast zwischen Hintergrund und Symbol. Mit `render_image(...,
background_opacity=min_opacity)` lässt sich der tiefste Punkt einer Animation auch selbst
rendern und prüfen.
