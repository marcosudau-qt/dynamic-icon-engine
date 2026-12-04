# Erweiterungspunkte und Invarianten

Zurück zum [Leitfaden](index.md) · Referenz: [Übersicht](../reference/index.md)

## Erweiterungspunkte (ohne Codeänderung)

| Punkt | Wie | Grenzen |
|---|---|---|
| Eigenes Grafikset | `GraphicSet.load(verzeichnis)` mit [Manifest](../reference/manifest-format.md) oder `GraphicSet(QImage, …)`; an `IconRenderer(graphic_set)` bzw. `IconController(graphic_set)` übergeben | nur Alpha-Masken; Ebenen `symbol`, `symbol_ext`, `symbol_ext_clearance`; Hintergrund immer vom Renderer |
| Handoptimierte Kleingrößen | `sizes` im Manifest bzw. `size_masks` | Maske exakt `size × size`, finale Platzierung bereits enthalten |
| Eigene Animationen | `AnimationRegistry.register(name, AnimationDefinition(...))`, Registry an `IconController(registry=…)` | nur Hintergrunddeckkraft; Übergänge `smooth`/`step` |
| Ohne Demo-Presets | `AnimationRegistry(include_generic_presets=False)` | `"none"` bleibt immer verfügbar |
| Andere Icongrößen | `IconRenderer(sizes=…)` | positive Ganzzahlen; bei Grafiksets mindestens 3 px |
| Kreisprofil statt Quadrat | `IconRenderer(profile=CircleProfile(border_color, border_width))` | kein Symbol, `symbol_ext=True` ungültig |
| Cachegröße | `IconRenderer(max_cached_icons=…)` | `0` schaltet den Icon-Cache ab |
| Abtastrate smooth | `IconController(frame_interval_ms=…)` | Ganzzahl `>= 10` |
| Zeitquelle | `IconController(clock=…)` | monotone Millisekunden; für Tests/Simulation |
| Lebensdauer | `IconController(parent=…)` | Qt-Elternschaft; `dispose()` bleibt empfohlen |

Für neue Fähigkeiten (weitere Ebenen, weitere Profile, weitere Übergänge) ist eine
Codeänderung und damit eine API-Entscheidung nötig. Neue Profile sollten wie `CircleProfile`
als unveränderliche Datenklasse an den Renderer gehen, damit Controller und Animation
unverändert bleiben.

## Invarianten

Jede Änderung muss diese Eigenschaften erhalten. Die Spalte „Beleg“ nennt den Test, der sie
prüft; „Code“ bedeutet: aus dem Quelltext abgeleitet, ohne eigenen Test.

| # | Invariante | Beleg |
|---|---|---|
| I1 | Kernmodule importieren nur Standardbibliothek, `PySide6` und sich selbst; kein `QtWidgets`; nichts aus `testlab` | `test_core_imports_only_stdlib_pyside6_and_itself` |
| I2 | Keine Host-Fachbegriffe in Kernmodulen | `test_core_has_no_domain_terms` |
| I3 | Standard-Registry enthält genau `none`, `pulse_slow`, `blink_fast`, `blink_triple` | `test_no_domain_presets_in_core` |
| I4 | Farben nur `#RRGGBB`, kanonisch groß, keine Ersatzfarben | `test_invalid_colors_raise_without_fallback` |
| I5 | Animation verändert nur die Hintergrund-Alpha; voll deckende Symbolpixel bleiben 100 % Symbolfarbe | `test_animation_only_changes_background_alpha` |
| I6 | Deckkraft stets in `[min_opacity, max_opacity]`; Zyklus beginnt bei `max_opacity`; Halt nur oben | `test_alpha_bounds_are_respected`, `test_smooth_curve_holds_only_at_the_top` |
| I7 | Endliche Animation endet nach genau `repetitions · period_ms` voll deckend, Timer aus | `test_finite_animation_ends_fully_opaque_after_exact_cycles`, `test_finite_animation_ends_fully_opaque_and_stops` |
| I8 | Frames aus monotoner Zeit, nie aus Tick-Zählung | `test_timer_start_stop_and_step_frames_follow_elapsed_time` |
| I9 | Genau ein Timer je Controller | `test_one_timer_per_controller` |
| I10 | Identisches Update startet nichts neu und sendet nichts | `test_identical_update_does_not_restart_running_animation` |
| I11 | Kein veralteter Frame nach Zustandswechsel; Reentrancy aus synchronen Slots sicher | `test_change_during_animation_has_no_stale_frames`, `test_synchronous_icon_slot_invalidates_old_run` |
| I12 | Nach `dispose()` kein Timer, kein Signal | `test_dispose_stops_timer_and_signals`, `test_no_signal_after_dispose_with_real_timer` |
| I13 | Ungültige Eingabe lässt letzten gültigen Zustand unverändert | `test_invalid_input_keeps_last_valid_state` |
| I14 | Laufende Animation nutzt Definitions-Snapshot; Registry-Änderungen wirken ab Neustart/`replay()` | `test_replay_picks_up_reregistered_definition` |
| I15 | 16 px ist exakt 16 × 16, Quadrat ohne Rundung/Rand | `test_sixteen_px_is_exactly_16x16`, `test_static_output_is_full_opaque_square` |
| I16 | Jedes Icon enthält alle konfigurierten Größen; HiDPI nutzt native Pixmaps | `test_icon_contains_all_required_pixmap_sizes`, `test_hidpi_requests_use_native_pixmaps_without_rescaling` |
| I17 | Symbol und Erweiterung bleiben zueinander ausgerichtet; Sicherheitsabstand je Seite eingehalten | `test_custom_neutral_shape_is_centered_and_layers_stay_aligned`, `test_symbol_is_large_but_keeps_safety_margin` |
| I18 | Caches sind begrenzt | `test_cache_is_bounded`; Ebenen-/Maskencache: Code |
| I19 | Timer-Frames lösen kein Datei-I/O und keine Master-Skalierung aus (Masken im Konstruktor vorbereitet) | Code (`IconRenderer.__init__`) |
| I20 | `render_icon` nur mit `QGuiApplication` im GUI-Thread, verständlicher Fehler statt Qt-Abbruch | `test_render_image_without_gui_application_and_render_icon_is_guarded`, `test_icon_requires_gui_thread_even_with_cached_frame` |
| I21 | Kreisprofil: transparente Außenfläche, nur Füllung animiert, Kontur konstant | `test_circle_transparency_opacity_and_outline` |
| I22 | Grafikset-Dateinamen im Manifest sind einfache relative Namen (kein Pfadausbruch) | `test_broken_resources_give_readable_errors` |

## Änderungsregeln

- Öffentliche API ändern heißt: `__all__`, Referenzseite und
  [`api_inventory.json`](../reference/api_inventory.json) gemeinsam anpassen; das
  [Prüfskript](../reference/index.md#prüfskript) muss danach mit Exitcode `0` enden.
- Neue öffentliche Namen gehören entweder in `__all__` oder bekommen einen führenden
  Unterstrich. Namen ohne Unterstrich außerhalb von `__all__` meldet das Prüfskript, bis sie
  als `submodule`/`internal` klassifiziert sind.
- Verhalten, das eine Invariante berührt, braucht einen Test in `tests/`.
