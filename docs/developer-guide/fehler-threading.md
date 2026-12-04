# Fehler- und Threadingmodell

Zurück zum [Leitfaden](index.md) · Referenz: [Fehler](../reference/errors.md),
[Controller](../reference/controller.md)

## Fehlermodell

Grundsätze, wie sie der Code umsetzt:

- **Früh und laut:** Ungültige Eingaben werden beim Setzen/Rendern abgewiesen, nicht still
  korrigiert. Es gibt keine Ersatzfarben und keine Ersatzanimationen.
- **Zustand bleibt gültig:** `IconController.set_appearance()` validiert vollständig, bevor es
  etwas ändert. Bei einem Fehler bleiben Erscheinungsbild, Animation und angezeigtes Icon
  unverändert (`test_invalid_input_keeps_last_valid_state`).
- **Ressourcenfehler sind lesbar:** Jeder Lade-/Formatfehler eines Grafiksets wird zu
  `GraphicSetError` mit deutscher Meldung und betroffenem Pfad
  (`test_broken_resources_give_readable_errors`, 16 Varianten).
- **Laufzeit ist fehlerfrei:** Animationsframes rendern nur bereits validierte Zustände mit
  vorbereiteten Masken; im Timer-Callback entstehen im Normalfall keine Ausnahmen.

| Kategorie | Typ | Typische Ursache | Reaktion des Hosts |
|---|---|---|---|
| Eingabe | `InvalidAppearanceError` | Farbe, `symbol_ext`, unbekannte Animation | Eingabe korrigieren; Zustand ist unverändert |
| Animation | `InvalidAnimationError` | Definition, Name, Registry, `replay()` nach Entfernen | Definition korrigieren |
| Ressource | `GraphicSetError` | Manifest, Bilddatei, fehlende Daten im Frozen-Build | Ressourcen/Build prüfen |
| Programmierfehler | `ValueError`, `TypeError`, `RuntimeError` | falsche Konstruktorargumente, falscher Thread, keine `QGuiApplication` | Code korrigieren |

Die letzte Zeile ist bewusst kein Widerspruch mehr: Der Docstring von `errors.py` beschreibt
seit 1.0.0 ausdrücklich, dass Programmier- und Umgebungsfehler eingebaute Typen verwenden. Die
vollständige Liste steht in der
[Fehlerreferenz](../reference/errors.md#fehler-außerhalb-der-hierarchie)
([Offene Verträge](offene-vertraege.md), A4).

## Threadingmodell

| Objekt / Aufruf | Erlaubter Thread | Durchsetzung | Beleg |
|---|---|---|---|
| `IconController(...)` | GUI-Thread einer bestehenden `QGuiApplication` | `RuntimeError` | `test_requires_gui_application_thread` |
| `set_appearance`, `replay`, `stop_animation`, `dispose` | GUI-Thread | `RuntimeError` (ohne Zustandsänderung) | `test_dispose_rejects_worker_thread_without_mutation` |
| `IconRenderer.render_icon` | GUI-Thread einer bestehenden `QGuiApplication` (auch bei Cachetreffer) | `RuntimeError` | `test_icon_requires_gui_thread_even_with_cached_frame` |
| `IconRenderer.render_image` | beliebig, auch ohne Anwendung – aber nur mit eigenem Renderer je Thread | nicht durchgesetzt | `test_render_image_without_gui_application_and_render_icon_is_guarded` |
| `GraphicSet`, `AnimationRegistry` | ein Thread je Instanz | nicht durchgesetzt | – (aus Code abgeleitet: ungeschützte Caches/Dicts) |
| reine Funktionen in `animation` | beliebig | – | – |

Hinweise:

- Eine `QCoreApplication` genügt für `render_icon` nicht (`QPixmap` braucht die GUI-Anwendung);
  das wird mit `RuntimeError` statt eines Qt-Abbruchs gemeldet.
- Ein Renderer im Arbeitsthread lädt mit `graphic_set=None` sein **eigenes** Standardset
  (`GraphicSet.load_default()` erzeugt jedes Mal eine neue Instanz). Ein selbst übergebenes
  `GraphicSet` darf nicht zwischen Threads geteilt werden.
- Signale werden synchron im GUI-Thread gesendet; Slots in anderen Threads erhalten sie über
  Qt-Queued-Connections (Qt-Standardverhalten, nicht engine-spezifisch).

## Reentrancy aus synchronen Slots

`iconChanged` wird **synchron** gesendet, also mitten in `set_appearance()`, `replay()`,
`stop_animation()` oder einem Timer-Callback. Ein Slot darf dabei den Controller erneut
bedienen (neuen Zustand setzen, stoppen, `replay()`, `dispose()`). Damit ein überholter Lauf
danach nichts mehr bewirkt, gilt:

- Jeder Start, jedes `stop_animation()` und `dispose()` erhöht einen **Generationszähler**.
- Nach jedem synchronen Senden prüft der Code, ob die Generation noch die des aktuellen Laufs
  ist. Nur dann wird der Timer neu gestellt bzw. `animationFinished` gesendet.
- `_on_timeout` kehrt sofort zurück, wenn der Controller entsorgt ist oder keine Animation läuft.

Getestet für Start-, Zwischen- und Endframe jeweils mit `stop`, `dispose`, `replay`, Wechsel zu
statisch und Wechsel zu animiert (`test_synchronous_icon_slot_invalidates_old_run`). Diese
Absicherung entstand als Korrektur eines Reviewbefunds (Timer lief nach `dispose()` aus einem
Slot weiter) und ist eine harte Invariante.
