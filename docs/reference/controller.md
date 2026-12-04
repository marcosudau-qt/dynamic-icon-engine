# Referenz: Controller (`controller`)

Quelle: [`src/dynamic_icon_engine/controller.py`](../../src/dynamic_icon_engine/controller.py) ·
Tests: [`tests/test_controller.py`](../../tests/test_controller.py) ·
Ablauf und Lebenszyklus: [Entwicklerleitfaden](../developer-guide/datenfluss-lebenszyklus.md) ·
Zurück zur [Übersicht](index.md)

## `IconController`

```python
class IconController(QObject):
    iconChanged = Signal(QIcon)
    animationFinished = Signal()

    def __init__(self, graphic_set: GraphicSet | None = None, *,
                 renderer: IconRenderer | None = None,
                 registry: AnimationRegistry | None = None,
                 frame_interval_ms: int = 33,
                 clock: Callable[[], float] | None = None,
                 parent: QObject | None = None) -> None
```

Hält das aktuelle `IconAppearance`, führt die Hintergrundanimation aus und veröffentlicht
gerenderte Icons per Qt-Signal. Er besitzt oder steuert weder Fenster, Tray-Icon noch
Anwendung. Kein `QtWidgets`.

### Konstruktor

| Parameter | Regel | Fehler |
|---|---|---|
| – | es existiert eine `QGuiApplication`/`QApplication`; Aufruf in deren Thread | `RuntimeError` |
| `graphic_set` | nur ohne `renderer` wirksam (→ `IconRenderer(graphic_set)`); mit `renderer` muss es dasselbe Objekt wie `renderer.graphic_set` sein | `ValueError` bei Widerspruch |
| `renderer` | eigener `IconRenderer` (z. B. mit `CircleProfile` oder anderen `sizes`); Default `IconRenderer(graphic_set)` | – |
| `registry` | eigene `AnimationRegistry`; Default `AnimationRegistry()` mit generischen Presets | – |
| `frame_interval_ms` | Ganzzahl `>= 10`; Abtastintervall für *smooth*-Animationen | `ValueError` |
| `clock` | Funktion ohne Argumente → monotone Zeit in Millisekunden (`float`); Default `time.monotonic_ns() / 1e6`. Für deterministische Tests injizierbar | – |
| `parent` | Qt-Elternobjekt (Eigentümerschaft/Lebensdauer) | – |

Ein `renderer` und eine `registry` dürfen von mehreren Controllern im selben Thread geteilt werden
(die Tests teilen einen Renderer). Achtung: `dispose()` leert den Cache des geteilten Renderers.

### Signale

| Signal | Argumente | Wann |
|---|---|---|
| `iconChanged` | `QIcon` | **synchron** bei jeder sichtbaren Änderung: neues Erscheinungsbild, Animationsframe mit neuer 8-Bit-Alpha, Ende einer endlichen Animation, `stop_animation()` während einer Animation. Kein Signal, wenn sich `(Erscheinungsbild, Alpha)` nicht ändert |
| `animationFinished` | – | eine endliche Animation hat alle Wiederholungen abgeschlossen; folgt dem letzten (voll deckenden) `iconChanged` |

Nach `dispose()` werden keine Signale mehr gesendet (`blockSignals(True)`).

### Befehle

| Methode | Rückgabe | Verhalten |
|---|---|---|
| `set_appearance(appearance)` | `bool` | `True` bei Zustandsänderung: alte Animation stoppt sofort, erster Frame des neuen Zustands wird synchron gesendet. `False` bei identischem (normalisiertem) Zustand – eine laufende oder beendete Animation wird dann weder neu gestartet noch erneut gesendet – und nach `dispose()`. Der Identitätsvergleich erfolgt **vor** der Registry-Prüfung: Ein unveränderter Zustand bleibt auch dann ein No-op, wenn seine Animation inzwischen abgemeldet wurde (die laufende Animation nutzt weiter ihren Snapshot). Ungültig oder geänderter Zustand mit unbekannter Animation → `InvalidAppearanceError`, letzter gültiger Zustand bleibt unverändert |
| `replay()` | `bool` | startet die Animation des aktuellen Zustands neu (liest die Definition neu aus der Registry). `False` bei `"none"`, ohne Zustand oder nach `dispose()`. Ist der Name nicht mehr registriert: `InvalidAnimationError` |
| `stop_animation()` | `bool` | stoppt eine laufende Animation und zeigt voll deckenden Hintergrund; das Erscheinungsbild bleibt (erneutes Setzen ist idempotent). `True`, falls eine Animation lief |
| `dispose()` | `None` | idempotent; stoppt den Timer, blockiert Signale endgültig, leert den Renderer-Cache. Erster Aufruf nur im GUI-Thread (`RuntimeError` sonst, ohne Zustandsänderung) |
| `icon()` | `QIcon` | Kopie des aktuell gezeigten Icons; null-`QIcon` vor dem ersten Zustand |

`set_appearance`, `replay` und `stop_animation` prüfen ebenfalls den GUI-Thread und werfen sonst
`RuntimeError` – außer nach `dispose()`, dann liefern sie ohne Prüfung `False`.

### Eigenschaften (nur lesend)

| Eigenschaft | Typ | Bedeutung |
|---|---|---|
| `appearance` | `IconAppearance \| None` | letzter gültiger, normalisierter Zustand |
| `background_opacity` | `float` | Deckkraft des aktuell gezeigten Icons |
| `is_animating` | `bool` | Animation läuft (Timer gestellt) |
| `is_disposed` | `bool` | `dispose()` wurde aufgerufen |
| `active_definition` | `AnimationDefinition \| None` | Snapshot der Definition des aktuellen/letzten Laufs; `None` bei `"none"` |
| `registry` | `AnimationRegistry` | verwendete Registry |
| `renderer` | `IconRenderer` | verwendeter Renderer |

### Garantien und Grenzen

- Genau **ein** `QTimer` je Controller, Kind des Controllers, single-shot, `PreciseTimer`
  (`test_one_timer_per_controller`). Er wird nur bis zur nächsten möglichen sichtbaren Änderung
  gestellt (`next_update_delay_ms`, aufgerundet auf ganze Millisekunden).
- Jeder Frame wird aus `clock() - Startzeit` berechnet, nie aus Tick-Zählung
  (`test_timer_start_stop_and_step_frames_follow_elapsed_time`).
- Endliche Animation: nach `repetitions · period_ms` voll deckender Frame, Timer aus,
  `animationFinished` (`test_finite_animation_ends_fully_opaque_and_stops`).
- Kein veralteter Frame nach einem Zustandswechsel (`test_change_during_animation_has_no_stale_frames`).
- Reentrancy: Wechsel, Stop, Replay und Dispose aus einem **synchronen** `iconChanged`-Slot
  annullieren nachfolgende Timer- und Abschlussschritte des überholten Laufs (Generationszähler;
  `test_synchronous_icon_slot_invalidates_old_run`, 15 Kombinationen).
- Kein Signal nach `dispose()`, auch nicht mit echtem Timer
  (`test_dispose_stops_timer_and_signals`, `test_no_signal_after_dispose_with_real_timer`).
- Icon-Caching: Zwischenframes von *smooth*-Animationen werden nicht in den Icon-Cache des
  Renderers geschrieben (nur Alpha 255, Minimum/Maximum, *step*-Frames und statische Zustände).
- Idempotenz (DIE-RV02/A2): Wird die Animation eines aktiven Zustands aus der Registry
  entfernt, bleibt ein erneutes `set_appearance` mit **identischem** Zustand ein No-op
  (`False`); die laufende Animation läuft mit ihrem Snapshot weiter. Ein geänderter Zustand
  verlangt dagegen weiterhin eine registrierte Animation
  (`test_identical_set_appearance_after_unregister_is_a_noop`).

Geerbte `QObject`-Mitglieder (z. B. `setParent`, `deleteLater`, `blockSignals`) sind nicht Teil
dieser Referenz. Insbesondere `blockSignals(False)` nach `dispose()` ist nicht vorgesehen.

## Nicht exportierte Modulnamen

| Name | Status | Wert |
|---|---|---|
| `DEFAULT_FRAME_INTERVAL_MS` | `submodule` | `33` – Default von `frame_interval_ms` |
| `MIN_FRAME_INTERVAL_MS` | `submodule` | `10` – Untergrenze von `frame_interval_ms` |
