# Referenz: Renderer (`renderer`)

Quelle: [`src/dynamic_icon_engine/renderer.py`](../../src/dynamic_icon_engine/renderer.py) ·
Tests: [`tests/test_renderer.py`](../../tests/test_renderer.py),
[`tests/test_circle_profile.py`](../../tests/test_circle_profile.py) ·
Zurück zur [Übersicht](index.md)

Statisches Rendern: Erscheinungsbild + Hintergrunddeckkraft → `QImage` / `QIcon`. Der Renderer
kennt keine Zeit und keine Animation; das Feld `IconAppearance.animation` wird nur auf Typ
geprüft, nicht ausgewertet. Kein `QtWidgets`.

## `DEFAULT_SIZES`

```python
DEFAULT_SIZES: tuple[int, ...] = (16, 20, 24, 32, 48, 64, 128, 256)
```

Pixelgrößen, die jedes `QIcon` des Standardrenderers enthält. Bei 125/150/200 % Skalierung wählt
Qt für 16 logische Pixel direkt die native 20/24/32-px-Pixmap
(`test_hidpi_requests_use_native_pixmaps_without_rescaling`).

## `opacity_to_alpha`

```python
opacity_to_alpha(opacity: float) -> int
```

`int(round(opacity * 255.0))` – die tatsächlich gerenderte 8-Bit-Hintergrund-Alpha. Keine
Bereichsprüfung (die übernimmt `render_image`/`render_icon`). Der Cache-Schlüssel und die
Entscheidung „sichtbare Änderung“ des Controllers beruhen auf diesem Wert.

## `CircleProfile`

```python
@dataclass(frozen=True)
class CircleProfile:
    border_color: str | None = None
    border_width: int = 1
```

Alternatives Hintergrundprofil (seit 0.2.0): farbige Kreisscheibe auf transparenter Fläche,
optional mit fester Kontur. Kein Grafikset, kein Symbol.

| Feld | Regel | Fehler |
|---|---|---|
| `border_color` | `None` (keine Kontur) oder `#RRGGBB`; wird in `__post_init__` normalisiert (Großschreibung) | `InvalidAppearanceError` |
| `border_width` | `type(...) is int` und `>= 1`; Breite in Gerätepixeln jeder gerenderten Größe | `ValueError` (kein Engine-Fehlertyp) |

Geometrie: Einzug je Seite `min(max(2, size // 8), (size - 1) // 2)`, Durchmesser
`size - 2·Einzug`, Kantenglättung an. Die Kontur ist mit `QPen` mittig auf den Kreisrand gesetzt.
Nur die **Füllung** nutzt die Hintergrunddeckkraft; die Kontur bleibt voll deckend
(`test_circle_transparency_opacity_and_outline`).

## `IconRenderer`

```python
class IconRenderer:
    def __init__(self, graphic_set: GraphicSet | None = None, *,
                 sizes: Iterable[int] = DEFAULT_SIZES,
                 max_cached_icons: int = 64,
                 profile: CircleProfile | None = None) -> None
```

Konstruktor:

| Parameter | Regel | Fehler |
|---|---|---|
| `graphic_set` | `GraphicSet` oder `None` (→ `GraphicSet.load_default()`; mit `profile` bleibt es `None`) | `TypeError`; `ValueError`, wenn zusammen mit `profile`; `GraphicSetError` beim Laden des Standardsets |
| `sizes` | nicht leer, positive Ganzzahlen (nicht `bool`); Duplikate entfernt, aufsteigend sortiert | `ValueError` |
| `max_cached_icons` | Ganzzahl `>= 0` (nicht `bool`); `0` schaltet den Icon-Cache ab | `ValueError` |
| `profile` | `CircleProfile` oder `None` | `TypeError` |

Der Konstruktor bereitet für alle `sizes` die Masken einmal vor (mit und ohne Erweiterung).
Eine für den Sicherheitsabstand zu kleine Größe scheitert daher schon hier sauber mit
`GraphicSetError`. Danach finden beim Rendern dieser Größen weder Datei-I/O noch Skalierung der
Master statt.

| Mitglied | Rückgabe | Verhalten |
|---|---|---|
| `graphic_set` | `GraphicSet \| None` | verwendetes Set; `None` im Kreisprofil |
| `sizes` | `tuple[int, ...]` | konfigurierte Größen |
| `max_cached_icons` | `int` | Cachegrenze |
| `cached_icon_count` | `int` | aktuelle Anzahl gecachter Icons |
| `clear_cache()` | `None` | leert Icon- und Ebenencache (nicht den Maskencache des Grafiksets) |
| `validate(appearance)` | `IconAppearance` | normalisierte Kopie; `InvalidAppearanceError` (Regeln in [appearance](appearance.md#iconappearance)), zusätzlich bei `symbol_ext=True` ohne Ebene bzw. im Kreisprofil |
| `render_image(appearance, size, *, background_opacity=1.0)` | `QImage` | ein Bild `size × size`, `Format_ARGB32_Premultiplied`; ohne `QGuiApplication` nutzbar; nicht gecacht |
| `render_icon(appearance, *, background_opacity=1.0, cache=True)` | `QIcon` | eine Pixmap je Größe in `sizes`; benötigt `QGuiApplication` und deren GUI-Thread (auch bei Cachetreffern) |

Fehler beider Render-Methoden: `InvalidAppearanceError` (Erscheinungsbild), `ValueError`
(`background_opacity` nicht endlich oder außerhalb `[0, 1]`, auch `bool`; `size` keine positive
Ganzzahl), `RuntimeError` (`render_icon` ohne `QGuiApplication` bzw. außerhalb ihres Threads),
`GraphicSetError` (Größe zu klein für den Sicherheitsabstand).

> **Behoben in 1.0.0 (DIE-RV01):** Die Vordergrundmaske wird jetzt *vor* dem Öffnen des
> `QPainter` aufgelöst; jede Paint-Device-Freigabe erfolgt über `try/finally`. Eine zu kleine
> Größe (mit Standardset: `1` oder `2`) liefert weiterhin eine fangbare `GraphicSetError`,
> aber der Prozess endet nicht mehr mit einem Qt-Fatal-Fehler. Regressionstests laufen in
> getrennten Prozessen (`tests/test_invalid_sizes_subprocess.py`). Eine pauschale
> Mindestgröße gibt es nicht: `safety_margin = 0` erlaubt auch 1–2 px.

Pixelvertrag (Standardprofil):

- Hintergrund: vollflächiges Quadrat ohne Rundung oder Rand in `background_color` mit Alpha
  `opacity_to_alpha(background_opacity)` (`test_static_output_is_full_opaque_square`,
  `test_sixteen_px_is_exactly_16x16`).
- Vordergrund: Maske aus `GraphicSet.foreground_mask(size, symbol_ext)` in `symbol_color`,
  premultiplied *source-over* → voll deckende Symbolpixel bleiben exakt Symbolfarbe mit 100 %
  Alpha, keine Halos (`test_edges_have_no_halo`, `test_animation_only_changes_background_alpha`).

Caching:

- Icon-Cache (LRU, `max_cached_icons`): Schlüssel `(background_color, symbol_color, symbol_ext,
  alpha)`. `render_icon` gibt immer eine Kopie (`QIcon(icon)`) zurück
  (`test_cache_is_bounded`, `test_cached_icon_is_reused_and_equal`).
- Ebenencache (LRU, 96 Einträge, fest): eingefärbte Vordergrundebenen je `(symbol_color,
  symbol_ext, size)`.
- Im Kreisprofil enthält der Icon-Schlüssel ebenfalls `symbol_color`, obwohl sie nicht gezeichnet
  wird; zwei Erscheinungsbilder, die sich nur darin unterscheiden, belegen zwei Einträge.

Threading: Instanzen sind nicht threadsicher. `render_image` darf in einem Arbeitsthread mit
**eigenem** Renderer (und eigenem Grafikset) laufen; `render_icon` nur im GUI-Thread
(`test_icon_requires_gui_thread_even_with_cached_frame`,
`test_render_image_without_gui_application_and_render_icon_is_guarded`).

## Nicht exportierte Modulnamen

| Name | Status | Wert |
|---|---|---|
| `DEFAULT_MAX_CACHED_ICONS` | `submodule` | `64` – Default von `max_cached_icons` |
