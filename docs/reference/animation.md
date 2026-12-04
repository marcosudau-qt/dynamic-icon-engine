# Referenz: Animation (`animation`)

Quelle: [`src/dynamic_icon_engine/animation.py`](../../src/dynamic_icon_engine/animation.py) ·
Tests: [`tests/test_animation.py`](../../tests/test_animation.py) ·
Zurück zur [Übersicht](index.md)

Es gibt genau einen Animationsmechanismus: die **Deckkraft der Hintergrundfüllung** über die
Zeit. Symbol, Erweiterungsebene und eine Kontur des Kreisprofils behalten ihre Deckkraft.
Alle Werte werden aus monotoner verstrichener Zeit berechnet, nie aus gezählten Timer-Ticks;
die reinen Funktionen dieses Moduls beschreiben daher vollständig, was der Controller anzeigt.
Das Modul benötigt kein Qt.

## `AnimationDefinition`

```python
@dataclass(frozen=True)
class AnimationDefinition:
    min_opacity: float = 0.5
    max_opacity: float = 1.0
    period_ms: int = 1000
    transition: str = "smooth"
    repetitions: int | None = None
    hold_max_ms: int = 0
```

Unveränderliche Beschreibung einer Hintergrund-Deckkraftanimation. `__post_init__` ruft
[`validate_animation_definition`](#validate_animation_definition) auf; ungültige Werte werfen
bereits im Konstruktor [`InvalidAnimationError`](errors.md#invalidanimationerror).

| Feld | Regel | Bedeutung |
|---|---|---|
| `min_opacity` | endliche Zahl, `0 <= min_opacity <= max_opacity` | untere Deckkraft |
| `max_opacity` | endliche Zahl, `<= 1` | obere Deckkraft; jeder Zyklus beginnt hier |
| `period_ms` | Ganzzahl `> 0` | Zykluslänge **einschließlich** `hold_max_ms` |
| `transition` | `"smooth"` oder `"step"` | Kurvenform |
| `repetitions` | `None` (endlos) oder Ganzzahl `>= 1` | Anzahl Zyklen |
| `hold_max_ms` | Ganzzahl, `0 <= hold_max_ms < period_ms` | Haltezeit bei `max_opacity` am Zyklusanfang |

`bool` zählt in keinem Feld als Zahl. Die Engine erzwingt außer `period_ms > 0` **keine**
Mindestperiode (offener Punkt, siehe [Offene Verträge](../developer-guide/offene-vertraege.md)).

Kurvenform innerhalb eines Zyklus (`t` = Position im Zyklus, `rest = period_ms - hold_max_ms`):

- `t < hold_max_ms`: `max_opacity`.
- **smooth**: `max - (max - min) * 0.5 * (1 - cos(2π·u/rest))` mit `u = t - hold_max_ms`;
  in der ersten Hälfte von `rest` kosinusförmig auf `min_opacity`, in der zweiten zurück.
  Kein Halt unten.
- **step**: `max_opacity` bis `hold_max_ms + rest/2`, danach `min_opacity` bis Zyklusende.

Belege: `test_contract_fields_and_defaults_are_exact`, `test_invalid_definitions_are_rejected`,
`test_valid_edge_definitions`, `test_smooth_curve_holds_only_at_the_top`, `test_step_curve_edges`.

## `validate_animation_definition`

```python
validate_animation_definition(definition: object) -> AnimationDefinition
```

Prüft alle Regeln der Tabelle oben und gibt dasselbe Objekt zurück. Wirft
`InvalidAnimationError`, auch wenn `definition` keine `AnimationDefinition` ist. Wird vom
Konstruktor und erneut von `AnimationRegistry.register()` aufgerufen; damit werden auch
nachträglich (z. B. per `object.__setattr__`) manipulierte Instanzen bei der Registrierung
abgewiesen (`test_registry_revalidates_tampered_definitions`).

## `AnimationSample`

```python
class AnimationSample(NamedTuple):
    opacity: float
    finished: bool
```

Hintergrunddeckkraft zu einem Zeitpunkt. `finished` ist nur bei endlichen Animationen nach Ablauf
`True`.

## `sample_animation`

```python
sample_animation(definition: AnimationDefinition, elapsed_ms: float) -> AnimationSample
```

Deckkraft nach `elapsed_ms` Millisekunden monotoner Zeit.

- Negative Zeit zählt als `0` (`test_negative_elapsed_is_treated_as_start`).
- Endliche Animation: ab `elapsed_ms >= repetitions * period_ms` ist das Ergebnis
  `AnimationSample(1.0, True)` – **voll deckend, auch wenn `max_opacity < 1`**
  (`test_finite_animation_ends_fully_opaque_after_exact_cycles`).
- Sonst `AnimationSample(opacity, False)` mit der Kurvenform oben; das Ergebnis liegt immer in
  `[min_opacity, max_opacity]` (`test_alpha_bounds_are_respected`).

## `next_update_delay_ms`

```python
next_update_delay_ms(definition: AnimationDefinition, elapsed_ms: float,
                     frame_interval_ms: int) -> float | None
```

Verzögerung bis zur nächsten möglichen sichtbaren Änderung; `None`, wenn eine endliche Animation
beendet ist.

- In der Haltephase: genau bis zu deren Ende.
- **step**: genau bis zur nächsten Flanke (Mitte von `rest` bzw. Zyklusende).
- **smooth** außerhalb der Haltephase: `frame_interval_ms`.
- Nie über das Ende einer endlichen Animation hinaus; Ergebnis mindestens `1.0`.

`frame_interval_ms` wird hier nicht validiert (die Untergrenze `10` prüft nur der Controller).
Beleg: `test_next_update_delay`.

## `total_duration_ms`

```python
total_duration_ms(definition: AnimationDefinition) -> int | None
```

`repetitions * period_ms` für endliche Animationen, `None` für endlose.

## `TRANSITION_SMOOTH`, `TRANSITION_STEP`

```python
TRANSITION_SMOOTH = "smooth"
TRANSITION_STEP = "step"
```

Die beiden zulässigen Werte für `AnimationDefinition.transition`.

## `GENERIC_PRESETS`

```python
GENERIC_PRESETS: Mapping[str, AnimationDefinition]   # schreibgeschützt (MappingProxyType)
```

Generische Startwerte zur visuellen Prüfung, ohne fachliche Bedeutung. Sie werden standardmäßig
in jede `AnimationRegistry` übernommen (`include_generic_presets=True`).

| Name | `min_opacity` | `max_opacity` | `period_ms` | `transition` | `repetitions` | `hold_max_ms` |
|---|---|---|---|---|---|---|
| `pulse_slow` | 0.20 | 1.0 | 2800 | smooth | `None` | 240 |
| `blink_fast` | 0.40 | 1.0 | 600 | step | `None` | 0 |
| `blink_triple` | 0.25 | 1.0 | 400 | step | 3 | 0 |

Beleg: `test_generic_presets_have_the_specified_values`; die Werte gleicht zusätzlich das
[Prüfskript](index.md#prüfskript) gegen den Quelltext ab.

## `AnimationRegistry`

```python
class AnimationRegistry:
    def __init__(self, definitions: Mapping[str, AnimationDefinition] | None = None, *,
                 include_generic_presets: bool = True) -> None
```

Neutrale Zuordnung Name → `AnimationDefinition`. Nicht threadsicher; jede Instanz gehört zu dem
Thread, der sie benutzt (in der Praxis: GUI-Thread des Controllers).

Konstruktor: erst die `GENERIC_PRESETS` (falls `include_generic_presets`), danach `definitions`
mit `replace=True` – eigene Definitionen überschreiben also gleichnamige Presets.

Namensregel: regulärer Ausdruck `[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}` – 1 bis 64 Zeichen aus
`A-Z a-z 0-9 _ . -`, **erstes Zeichen Buchstabe oder Ziffer**. `"none"` ist reserviert.

| Methode | Rückgabe | Verhalten / Fehler |
|---|---|---|
| `register(name, definition, *, replace=False)` | `None` | prüft Name und Definition; `InvalidAnimationError` bei ungültigem/reserviertem Namen, ungültiger Definition oder vorhandenem Namen ohne `replace=True` |
| `unregister(name)` | `None` | `InvalidAnimationError` bei ungültigem, reserviertem oder unbekanntem Namen |
| `get(name)` | `AnimationDefinition \| None` | `None` für `"none"`; `InvalidAnimationError` für unbekannte Namen (auch für nicht hashbare Werte) |
| `name in registry` (`__contains__`) | `bool` | `True` für `"none"` und registrierte Namen; ein nicht hashbarer Wert wirft `TypeError` (siehe [Befund](../developer-guide/offene-vertraege.md)) |
| `names()` | `tuple[str, ...]` | `"none"` gefolgt von allen Namen in Registrierungsreihenfolge |

Eine ersetzte Definition wirkt erst für danach gestartete Animationen (neues Erscheinungsbild oder
`IconController.replay()`); laufende Animationen verwenden einen Snapshot
(`test_replay_picks_up_reregistered_definition`). Beleg der Regeln: `test_registry_rules`.

## Nicht exportierte Modulnamen

| Name | Status | Inhalt |
|---|---|---|
| `TRANSITIONS` | `submodule` | `("smooth", "step")` – Tupel der zulässigen Übergänge |
