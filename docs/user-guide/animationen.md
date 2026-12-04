# Animationen

Die Engine kennt genau eine Art von Animation: Die **Deckkraft des Hintergrunds** ändert sich
über die Zeit. Symbol, Erweiterungsebene und Kontur behalten ihre volle Deckkraft. Dadurch
bleibt das Symbol auch im „dunklen“ Moment einer Animation lesbar.

## Mitgelieferte Presets

Jede `AnimationRegistry` enthält standardmäßig drei neutrale Presets als Startwerte:

| Name | Verhalten |
|---|---|
| `pulse_slow` | weicher Puls zwischen 100 % und 20 %, 2,8 s je Zyklus, endlos |
| `blink_fast` | hartes Blinken zwischen 100 % und 40 %, 0,6 s je Zyklus, endlos |
| `blink_triple` | dreimal hartes Blinken (100 % / 25 %, je 0,4 s), danach statisch |

Dazu kommt der reservierte Name `"none"`: statisch, voll deckend, kein Timer. Die genauen Werte
stehen in der [API-Referenz](../reference/index.md).

```python
controller.set_appearance(IconAppearance("#FFDD32", "#202020", animation="pulse_slow"))
```

## Eigene Animation definieren

```python
from dynamic_icon_engine import AnimationDefinition, AnimationRegistry, IconController

breathe = AnimationDefinition(
    min_opacity=0.35,     # tiefster Wert der Hintergrunddeckkraft
    max_opacity=1.0,      # höchster Wert; jeder Zyklus beginnt hier
    period_ms=2000,       # Dauer eines Zyklus, einschließlich hold_max_ms
    transition="smooth",  # "smooth" (weich) oder "step" (hart umschalten)
    repetitions=None,     # None = endlos, sonst Anzahl der Zyklen (>= 1)
    hold_max_ms=300,      # so lange wird am Zyklusanfang bei max_opacity gehalten
)

registry = AnimationRegistry()               # mit Presets
registry.register("breathe", breathe)
controller = IconController(registry=registry)
controller.set_appearance(IconAppearance("#103C85", "#FFFFFF", animation="breathe"))
```

Regeln (Verstöße lösen `InvalidAnimationError` aus, bereits beim Erzeugen der Definition):

- `0 <= min_opacity <= max_opacity <= 1`, endliche Zahlen.
- `period_ms` ist eine Ganzzahl größer 0; `hold_max_ms` eine Ganzzahl mit
  `0 <= hold_max_ms < period_ms`.
- `repetitions` ist `None` oder eine Ganzzahl ab 1. `True`/`False` zählen nicht als Zahl.
- Namen: 1–64 Zeichen aus `A–Z a–z 0–9 _ . -`, beginnend mit Buchstabe oder Ziffer;
  `"none"` ist reserviert.

Weitere Möglichkeiten der Registry: Definitionen direkt beim Erzeugen übergeben
(`AnimationRegistry({"breathe": breathe})`), ersetzen (`register(..., replace=True)`), entfernen
(`unregister(name)`), auflisten (`names()`) und die Presets weglassen
(`AnimationRegistry(include_generic_presets=False)`).

## Wie eine Animation abläuft

- **smooth:** Nach `hold_max_ms` bei `max_opacity` sinkt die Deckkraft in einer weichen
  Kosinuskurve über die halbe Restzeit auf `min_opacity` und steigt in der anderen Hälfte wieder
  an. Unten wird nicht gehalten.
- **step:** `max_opacity` für `hold_max_ms` plus die halbe Restzeit, danach `min_opacity` für
  die andere Hälfte.
- **Endliche Animation** (`repetitions` gesetzt): Nach genau `repetitions × period_ms` ist der
  Hintergrund wieder **voll deckend (100 %)** – auch wenn `max_opacity` kleiner ist –, der Timer
  stoppt und der Controller sendet `animationFinished()`.
- Alle Werte werden aus der tatsächlich vergangenen Zeit berechnet, nicht aus gezählten
  Timer-Schritten. Ein kurz blockierter GUI-Thread verschiebt die Animation daher nicht.

Mit `sample_animation(definition, elapsed_ms)` lässt sich der Verlauf ohne Qt berechnen, etwa
um eine eigene Definition vorab zu prüfen:

```python
from dynamic_icon_engine import GENERIC_PRESETS, sample_animation

for t in (0, 500, 1000, 1400):
    print(t, sample_animation(GENERIC_PRESETS["pulse_slow"], t))
```

## Steuern: wechseln, stoppen, erneut auslösen

| Aufruf | Wirkung |
|---|---|
| `set_appearance(neu)` | beendet die laufende Animation sofort und zeigt synchron das erste Bild des neuen Aussehens. Danach kommt kein Bild der alten Animation mehr. |
| `set_appearance(gleich)` | ändert nichts und gibt `False` zurück – eine laufende Animation läuft weiter, eine beendete startet **nicht** neu. |
| `replay()` | startet die Animation des aktuellen Aussehens bewusst von vorn (z. B. eine endliche Benachrichtigung). `False` bei `"none"`. |
| `stop_animation()` | stoppt eine laufende Animation, das Aussehen bleibt, der Hintergrund wird voll deckend. |

Zustandsabfragen: `is_animating`, `background_opacity`, `active_definition`.

Wird eine Definition in der Registry ersetzt, betrifft das erst den nächsten Start
(`set_appearance` mit anderem Aussehen oder `replay()`); eine laufende Animation behält ihre
Definition.

## Empfehlungen

- Die Engine verlangt nur `period_ms > 0`. Vermeiden Sie schnelle Blinkfolgen mit mehr als drei
  Wechseln pro Sekunde (Stroboskop-Effekt). Das [Testlabor](testlabor.md) erlaubt deshalb nur
  Perioden ab 200 ms.
- Für dauerhafte Zustände eignen sich statische Icons oder ein langsamer Puls; endliche
  Animationen eignen sich für kurze Hinweise.
- Sehr niedrige `min_opacity` lassen das Quadrat auf Taskleisten mit ähnlicher Farbe fast
  verschwinden – im Testlabor auf hellem und dunklem Hintergrund prüfen.

Beispiele: [examples/pulse_animation.py](../../examples/pulse_animation.py),
[examples/finite_animation.py](../../examples/finite_animation.py).

Weiter mit [Grafiksets](grafiksets.md).
