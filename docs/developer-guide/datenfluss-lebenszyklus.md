# Datenfluss und Lebenszyklus

Zurück zum [Leitfaden](index.md) · Referenz: [Controller](../reference/controller.md),
[Animation](../reference/animation.md), [Renderer](../reference/renderer.md)

## Vom Erscheinungsbild zum Signal

```mermaid
sequenceDiagram
    participant H as Host
    participant C as IconController
    participant Reg as AnimationRegistry
    participant R as IconRenderer
    participant T as QTimer (single-shot)
    H->>C: set_appearance(appearance)
    C->>R: validate(appearance)
    R-->>C: normalisierte Kopie oder InvalidAppearanceError
    C->>Reg: name in registry / get(name)
    alt identisch zum aktuellen Zustand
        C-->>H: False (kein Signal, kein Neustart)
    else neuer Zustand
        C->>T: stop()
        C->>C: Generation+1, Startzeit = clock()
        C->>R: render_icon(appearance, background_opacity=Startwert)
        C-->>H: iconChanged(QIcon) (synchron)
        C->>T: start(next_update_delay_ms) – nur wenn Lauf noch aktuell
        C-->>H: True
    end
    T->>C: timeout
    C->>C: sample_animation(definition, clock() - Startzeit)
    C-->>H: iconChanged(QIcon), nur bei geänderter 8-Bit-Alpha
    opt endliche Animation abgelaufen
        C-->>H: iconChanged (voll deckend), animationFinished()
    end
```

Schritte im Detail (Quelle: [`controller.py`](../../src/dynamic_icon_engine/controller.py)):

1. **Validierung** – `IconRenderer.validate()` normalisiert Farben und prüft Typen sowie die
   Verfügbarkeit von `symbol_ext`. Danach prüft der Controller, ob der Animationsname in seiner
   Registry steht. Jeder Fehler lässt den bisherigen Zustand unberührt.
2. **Identität** – Ist das normalisierte Erscheinungsbild gleich dem aktuellen, passiert nichts
   (`False`). Eine laufende oder schon beendete endliche Animation wird nicht neu gestartet.
3. **Start** – Timer stoppen, Generationszähler erhöhen, Definition als **Snapshot** übernehmen
   (spätere Änderungen an der Registry wirken erst bei Neustart/`replay()`), Startzeit aus der
   Uhr lesen, ersten Frame (`max_opacity` bzw. `1.0` bei `"none"`) synchron senden.
4. **Planung** – `next_update_delay_ms()` liefert die Zeit bis zur nächsten möglichen
   sichtbaren Änderung: Ende der Haltephase, nächste Stufenflanke oder `frame_interval_ms` bei
   *smooth*. Der einzelne Timer wird auf diesen Wert (aufgerundet) gestellt.
5. **Frame** – beim Timeout wird die Deckkraft aus `clock() - Startzeit` berechnet. Ein Signal
   entsteht nur, wenn sich `(Erscheinungsbild, opacity_to_alpha(Deckkraft))` gegenüber dem
   zuletzt gezeigten Icon ändert.
6. **Ende** – endliche Animation: voll deckender Frame (Deckkraft `1.0`, auch wenn
   `max_opacity < 1`), Timer aus, `animationFinished`.

## Monotone Zeit statt Tick-Zählung

Die Kurve ist eine reine Funktion `sample_animation(definition, elapsed_ms)`. Der Timer entscheidet
nur, *wann* erneut abgetastet wird. Verspätete Timer (ausgelastete Ereignisschleife, Energiesparen)
verschieben daher keine Phase; es werden höchstens Zwischenframes ausgelassen. Die Uhr ist als
`clock`-Parameter injizierbar; die Tests nutzen eine deterministische `FakeClock`
([`tests/conftest.py`](../../tests/conftest.py)).

Übergänge innerhalb eines Zyklus (`rest = period_ms - hold_max_ms`):

| Phase | smooth | step |
|---|---|---|
| `0 <= t < hold_max_ms` | `max_opacity` | `max_opacity` |
| erste Hälfte von `rest` | Kosinus fallend auf `min_opacity` | `max_opacity` |
| zweite Hälfte von `rest` | Kosinus steigend auf `max_opacity` | `min_opacity` |

## Zustände des Controllers

```mermaid
stateDiagram-v2
    [*] --> Leer: IconController(...)
    Leer --> Statisch: set_appearance(animation="none")
    Leer --> Animiert: set_appearance(animierte Animation)
    Statisch --> Animiert: set_appearance(anderer Zustand)
    Animiert --> Statisch: set_appearance(...) / stop_animation()
    Animiert --> Beendet: endliche Animation abgelaufen
    Beendet --> Animiert: replay() / neuer Zustand
    Statisch --> Animiert: replay() (nur wenn Animation ≠ none)
    Leer --> Entsorgt: dispose()
    Statisch --> Entsorgt: dispose()
    Animiert --> Entsorgt: dispose()
    Beendet --> Entsorgt: dispose()
    Entsorgt --> [*]
```

„Statisch“ umfasst auch einen per `stop_animation()` angehaltenen animierten Zustand: das
Erscheinungsbild bleibt, `is_animating` ist `False`, der Hintergrund voll deckend; `replay()`
startet die Animation erneut.

| Zustand | `appearance` | `is_animating` | Timer | Signale |
|---|---|---|---|---|
| Leer | `None` | `False` | aus | keine; `icon()` ist null |
| Statisch | gesetzt | `False` | aus | nur bei neuem Zustand |
| Animiert | gesetzt | `True` | genau einer gestellt | Frames, ggf. Abschluss |
| Beendet | gesetzt | `False` | aus | erneut erst bei neuem Zustand/`replay()` |
| Entsorgt | unverändert | `False` | aus | **nie mehr**; alle Befehle liefern `False` |

## Lebenszyklus im Host

1. `QApplication`/`QGuiApplication` erzeugen (gehört dem Host).
2. `IconController(...)` im GUI-Thread erzeugen, optional mit `parent=` an ein Host-Objekt hängen.
3. `iconChanged` mit Tray-/Fenstericon verbinden, dann `set_appearance(...)` aufrufen.
4. Vor dem Verwerfen `dispose()` aufrufen (z. B. in `aboutToQuit` oder `closeEvent`); danach
   kommt garantiert kein Timer- oder Signalereignis mehr. Der Timer ist ein Kind des Controllers
   und wird mit ihm zerstört.

Beispiele: [`examples/tray_example.py`](../../examples/tray_example.py) (Host-Lebenszyklus) und
`TestLabWindow.closeEvent` im [Testlabor](testlab-werkzeuge.md).
