# Referenz: Grafikset (`graphic_set`)

Quelle: [`src/dynamic_icon_engine/graphic_set.py`](../../src/dynamic_icon_engine/graphic_set.py) ·
Tests: [`tests/test_graphic_set.py`](../../tests/test_graphic_set.py) ·
Dateiformat: [Manifestformat](manifest-format.md) ·
Zurück zur [Übersicht](index.md)

Ein Grafikset besteht ausschließlich aus **Alpha-Masken**; Farben setzt der Renderer. Der
Hintergrund ist nie Teil eines Grafiksets. Das Modul nutzt `QtCore`/`QtGui` (`QImage`,
`QPainter`), aber kein `QtWidgets` und braucht keine `QGuiApplication`.

## `LAYER_SYMBOL`, `LAYER_SYMBOL_EXT`, `LAYER_SYMBOL_EXT_CLEARANCE`

```python
LAYER_SYMBOL = "symbol"
LAYER_SYMBOL_EXT = "symbol_ext"
LAYER_SYMBOL_EXT_CLEARANCE = "symbol_ext_clearance"
```

| Ebene | Pflicht | Bedeutung |
|---|---|---|
| `symbol` | ja | Hauptsymbol |
| `symbol_ext` | nein | Zusatzebene, in Symbolfarbe gezeichnet, wenn `IconAppearance.symbol_ext` wahr ist |
| `symbol_ext_clearance` | nein, nur mit `symbol_ext` | wird bei eingeblendeter Zusatzebene aus `symbol` ausgeschnitten (Kontrastspalt) |

## `GraphicSet`

```python
class GraphicSet:
    def __init__(self, symbol: QImage, symbol_ext: QImage | None = None,
                 symbol_ext_clearance: QImage | None = None, *, name: str = "custom",
                 safety_margin: float = 0.0625,
                 size_masks: Mapping[str, Mapping[int, QImage]] | None = None,
                 description: str = "") -> None
```

Validiertes, renderbereites Maskenset. Nach der Konstruktion von außen unveränderlich; intern
werden berechnete Masken je Größe in einem begrenzten LRU-Cache (64 Einträge) gehalten.
**Nicht threadsicher:** eine Instanz nicht gleichzeitig aus mehreren Threads verwenden (der
Cache ist ein ungeschütztes `OrderedDict`; aus dem Code abgeleitet, nicht durch Test belegt).

Konstruktorregeln (alle Verstöße → [`GraphicSetError`](errors.md#graphicseterror)):

- `safety_margin`: endliche Zahl (nicht `bool`) in `[0, 0.25)`; Anteil der Kantenlänge je Seite.
- `symbol_ext_clearance` nur zusammen mit `symbol_ext`.
- Jedes Bild muss nicht leer sein und einen Alphakanal haben; es wird auf den Alphakanal
  reduziert (Farbe wird verworfen).
- Alle Mastermasken haben dieselbe Pixelgröße wie `symbol`.
- `symbol` und (falls vorhanden) `symbol_ext` dürfen nicht vollständig transparent sein.
- `size_masks`: Schlüssel = Ebenenname einer vorhandenen Ebene; je Ebene Ganzzahl `>= 1`
  (nicht `bool`) → Bild mit exakt `size × size` Pixeln.
- Jede übergebene Ebene muss ein `QImage` sein; `symbol=None`, Zeichenketten und andere Typen
  ergeben `GraphicSetError` („QImage erwartet“) statt `KeyError`/`AttributeError`.

Geometrie: `symbol` und `symbol_ext` werden anhand ihrer **gemeinsamen** Alpha-Bounding-Box
(`content_bounds`) quadratisch zugeschnitten, einmal proportional (Flächenmittelung,
`SmoothTransformation`) auf `size - 2·margin` skaliert und zentriert. `margin` je Seite ist
`max(1, int(size · safety_margin + 0.5))` Pixel, bei `safety_margin == 0` genau `0`
(16 px → 1 px; 48 px → 3 px; 256 px → 16 px). Die Freistellmaske beeinflusst die Geometrie nicht.
Größenspezifische Masken (`size_masks`) werden **unverändert** verwendet und müssen die finale
Platzierung bereits enthalten.

| Eigenschaft / Methode | Rückgabe | Bedeutung |
|---|---|---|
| `name` | `str` | Name (Konstruktor: `str(name)`; aus Manifest: Feld `name`, sonst `"unnamed"`) |
| `description` | `str` | freie Beschreibung (Manifestfeld `description`) |
| `has_symbol_ext` | `bool` | Ebene `symbol_ext` vorhanden |
| `has_symbol_ext_clearance` | `bool` | Ebene `symbol_ext_clearance` vorhanden |
| `safety_margin` | `float` | Sicherheitsabstand als Anteil |
| `source_size` | `tuple[int, int]` | Pixelgröße der Mastermasken |
| `content_bounds` | `tuple[int, int, int, int]` | gemeinsame Alpha-Bounding-Box `(x, y, w, h)` in den Mastern |
| `tuned_sizes(layer="symbol")` | `tuple[int, ...]` | aufsteigend sortierte Größen mit handoptimierter Maske für `layer` |
| `layer_mask(layer, size)` | `QImage` | Maske einer Ebene, `size × size`, `Format_ARGB32_Premultiplied`, weiß; `GraphicSetError` bei fehlender Ebene, ungültiger Größe oder zu kleiner Größe für den Sicherheitsabstand |
| `foreground_mask(size, symbol_ext)` | `QImage` | alles, was in Symbolfarbe gezeichnet wird: ohne Erweiterung die Symbolmaske, mit Erweiterung Symbol minus Freistellmaske plus Erweiterung; `GraphicSetError`, wenn `symbol_ext` angefordert, aber nicht vorhanden |
| `load(location)` (Klassenmethode) | `GraphicSet` | lädt ein Verzeichnis mit `manifest.json`, siehe unten |
| `load_default()` (Klassenmethode) | `GraphicSet` | lädt das mitgelieferte Standardset |

Zurückgegebene Masken stammen aus dem Cache; Aufrufer dürfen sie nicht verändern (Qt teilt
`QImage`-Daten implizit, Schreibzugriffe erzeugen zwar eine Kopie, sind aber nicht vorgesehen).

Mindestgröße: mit `safety_margin > 0` sind Größen `1` und `2` px ungültig (`GraphicSetError
„Icongröße … ist für den Sicherheitsabstand zu klein“`). Mit `safety_margin = 0` sind sie
gültig. Der Renderer prüft die Größe und die Vordergrundmaske vor dem Öffnen des `QPainter`;
die Ausnahme ist damit gefahrlos fangbar (DIE-RV01, siehe
[Renderer-Referenz](renderer.md#iconrenderer)).

### `GraphicSet.load`

```python
GraphicSet.load(location: str | os.PathLike[str] | Traversable) -> GraphicSet
```

`location` ist ein Pfad oder ein `importlib.resources`-Traversable (funktioniert in Wheels,
Zip-Importen und eingefrorenen Anwendungen). Das Manifest wird vollständig geprüft, bevor
Bilder gelesen werden; danach gelten alle Konstruktorregeln. Jeder Lade- oder Formatfehler
(fehlende Datei, nicht lesbare Datei, defektes PNG, ungültiges JSON, unbekannte Ebene, unsicherer
Dateiname, ungültige Größe) erzeugt `GraphicSetError` mit lesbarer deutscher Meldung, die den
betroffenen Pfad nennt. Größenschlüssel müssen ASCII-Dezimalziffern sein; Unicode-Ziffern werden
als `GraphicSetError` abgewiesen (DIE-RV02/A3).

Belege: `test_load_from_path_and_string`, `test_broken_resources_give_readable_errors`,
`test_missing_directory`, `test_invalid_images_in_constructor`.

## `default_graphic_set_location`

```python
default_graphic_set_location() -> Traversable
```

`importlib.resources.files("dynamic_icon_engine").joinpath("resources", "default")` – Ort des
mitgelieferten Standardsets. Eingefrorene Anwendungen müssen die Datendateien mitnehmen
(PyInstaller: `--collect-data dynamic_icon_engine` gegen das **installierte** Paket); fehlen sie,
meldet `GraphicSet.load_default()` `GraphicSetError: Grafikset-Manifest: Datei nicht gefunden: …`.

## Nicht exportierte Modulnamen

Über `dynamic_icon_engine.graphic_set` erreichbar, aber nicht in `__all__`:

| Name | Status | Wert / Zweck |
|---|---|---|
| `LAYERS` | `submodule` | `(LAYER_SYMBOL, LAYER_SYMBOL_EXT, LAYER_SYMBOL_EXT_CLEARANCE)` |
| `MANIFEST_FILE` | `submodule` | `"manifest.json"` |
| `MANIFEST_FORMAT` | `submodule` | `"dynamic-icon-engine.graphic-set"` |
| `MANIFEST_FORMAT_VERSION` | `submodule` | `1` |
| `DEFAULT_SAFETY_MARGIN` | `submodule` | `1/16` (`0.0625`) |
| `MAX_SAFETY_MARGIN` | `submodule` | `0.25` (exklusive Obergrenze) |
| `safety_margin_px(size, safety_margin)` | `internal` | Randbreite in Pixeln (Formel oben) |
| `alpha_bounds(image)` | `internal` | Bounding-Box aller Pixel mit Alpha > 0 oder `None` |
| `alpha_values(image)` | `internal` | Alpha-Bytes zeilenweise (`width · height`) |
| `place_mask(normalized, size, safety_margin)` | `internal` | skaliert eine normalisierte Quadratmaske in ein `size × size`-Icon |

`safety_margin_px`, `alpha_bounds` und `place_mask` (sowie die privaten Helfer `_to_mask`,
`_square_crop`) werden vom Entwicklerwerkzeug `tools/derive_default_graphic_set.py` importiert.
Das macht sie nicht zur API; Änderungen müssen nur mit diesem Werkzeug abgestimmt werden.
