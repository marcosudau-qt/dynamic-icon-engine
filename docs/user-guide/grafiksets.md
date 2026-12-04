# Grafiksets

Ein Grafikset liefert die **Formen** des klassischen Quadrat-Icons – als reine Alpha-Masken.
Farben kommen immer aus `IconAppearance`; die Farbinformation der Bilder wird ignoriert. Der
Hintergrund ist nie Teil eines Grafiksets, ihn erzeugt der Renderer.

| Ebene | Pflicht | Bedeutung |
|---|---|---|
| `symbol` | ja | das Hauptsymbol |
| `symbol_ext` | nein | Erweiterungsebene, sichtbar bei `IconAppearance(..., symbol_ext=True)` |
| `symbol_ext_clearance` | nein (nur mit `symbol_ext`) | wird bei sichtbarer Erweiterung aus dem Symbol ausgeschnitten → Kontrastspalt |

## Das mitgelieferte Standard-Grafikset

`IconRenderer()` und `IconController()` ohne Argumente verwenden das mitgelieferte Set
(`GraphicSet.load_default()`). Es enthält alle drei Ebenen und für 16, 20, 24 und 32 px
handoptimierte Masken. Die Dateien liegen im installierten Paket unter
`dynamic_icon_engine/resources/default/` und werden über `importlib.resources` gelesen – das
funktioniert auch in Wheels, Zip-Importen und eingefrorenen Anwendungen.

## Eigene Masken direkt aus `QImage`s

```python
from PySide6.QtGui import QImage
from dynamic_icon_engine import GraphicSet, IconController, IconRenderer

symbol = QImage("mein_symbol.png")       # mit Alphakanal
ext = QImage("mein_zusatz.png")          # gleiche Pixelgröße wie symbol
gap = QImage("mein_spalt.png")           # gleiche Pixelgröße wie symbol

graphic_set = GraphicSet(symbol, ext, gap, name="mein-set")
controller = IconController(graphic_set)         # oder: IconController(renderer=IconRenderer(graphic_set))
```

Anforderungen an die Masken:

- Jede Maske braucht einen **Alphakanal**; maßgeblich ist nur die Deckkraft der Pixel.
- Alle Masken eines Sets haben **dieselbe Pixelgröße** (empfohlen: quadratisch, z. B. 256 oder
  512 px).
- `symbol` und gegebenenfalls `symbol_ext` dürfen nicht vollständig transparent sein.
- `symbol_ext_clearance` ist nur zusammen mit `symbol_ext` erlaubt.

Platzierung: Symbol und Erweiterung werden anhand ihres **gemeinsamen** sichtbaren Bereichs
proportional skaliert und zentriert. Rund um das Symbol bleibt ein Sicherheitsabstand von
`safety_margin` (Standard 1/16 der Kantenlänge, mindestens 1 Pixel je Seite; erlaubt ist
`0 <= safety_margin < 0.25`). Leerer Rand in den Quellbildern spielt daher keine Rolle.

Jede Größe wird einmal aus der großen Maske berechnet und zwischengespeichert;
Animationsschritte lösen weder Dateizugriffe noch erneute Skalierung aus.

## Grafikset als Verzeichnis mit `manifest.json`

Für die Auslieferung mit einer Anwendung eignet sich ein Verzeichnis mit PNG-Dateien und einem
Manifest:

```text
mein_set/
├── manifest.json
├── symbol.png
├── symbol_ext.png
└── symbol_ext_clearance.png
```

```json
{
  "format": "dynamic-icon-engine.graphic-set",
  "format_version": 1,
  "name": "mein-set",
  "description": "optional",
  "safety_margin": 0.0625,
  "layers": {
    "symbol":               {"file": "symbol.png", "sizes": {"16": "symbol_16.png"}},
    "symbol_ext":           {"file": "symbol_ext.png"},
    "symbol_ext_clearance": {"file": "symbol_ext_clearance.png"}
  }
}
```

```python
graphic_set = GraphicSet.load("pfad/zu/mein_set")
```

- `format` und `format_version` (derzeit `1`) sind Pflicht, ebenso `layers.symbol`.
- Dateinamen müssen einfache relative Namen im selben Verzeichnis sein (keine Unterordner,
  kein `..`, keine absoluten Pfade).
- `location` darf ein Pfad oder ein `importlib.resources`-Objekt sein, z. B.
  `GraphicSet.load(importlib.resources.files("meine_app").joinpath("icons", "mein_set"))`.
- Zusätzliche Schlüssel auf oberster Ebene (z. B. für eigene Herkunftsangaben) werden
  ignoriert; unbekannte Ebenennamen unter `layers` dagegen sind ein Fehler.

### Handoptimierte kleine Größen

Bei 16–24 px können automatisch verkleinerte Formen weich oder unruhig wirken. Unter `sizes`
lassen sich für einzelne Pixelgrößen eigene Masken hinterlegen. Sie werden **unverändert**
verwendet, müssen also genau `size × size` Pixel groß sein und das Symbol bereits an der
endgültigen Position enthalten (einschließlich Sicherheitsabstand). Beim direkten Erzeugen
entspricht das dem Argument `size_masks={"symbol": {16: QImage(...)}}`.

## Freistellmaske gestalten

Die Freistellmaske ist typischerweise eine etwas **breitere** Version der Erweiterungsebene.
Wo sie deckt, wird das Symbol entfernt, bevor die Erweiterung darübergelegt wird. So entsteht
um die Erweiterung ein Spalt in Hintergrundfarbe. Bei sehr kleinen Größen kann ein einseitiger
oder handoptimierter Spalt besser lesbar sein.

![Eigenes Grafikset: Ring mit Punkt, mit und ohne diagonalen Balken in 16 bis 64 px](../assets/user-guide/eigenes-grafikset.png)

*Aufnahme von [examples/custom_graphic_set.py](../../examples/custom_graphic_set.py). Die Masken
werden zur Laufzeit gezeichnet ([examples/demo_graphics.py](../../examples/demo_graphics.py));
mit `--export VERZEICHNIS` schreibt das Beispiel sie als PNG-Dateien samt `manifest.json`.*

## Fehler beim Laden

Alle Probleme – fehlende Datei, defektes PNG, Bild ohne Alphakanal, leere Maske,
unterschiedliche Größen, ungültiges Manifest, unzulässiger Dateiname – melden sich als
`GraphicSetError` mit einer lesbaren Meldung. Es gibt keinen stillen Rückfall auf das
Standard-Grafikset. Siehe [Fehlersuche](fehlersuche.md).

Weiter mit [Integration](integration.md).
