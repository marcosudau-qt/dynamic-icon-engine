# Aussehen festlegen

## `IconAppearance`

Ein Aussehen besteht aus vier Feldern. Die Klasse ist unveränderlich (frozen dataclass);
für ein anderes Aussehen erzeugen Sie ein neues Objekt.

```python
from dynamic_icon_engine import IconAppearance

IconAppearance(
    background_color="#103C85",   # Hintergrund (Quadrat bzw. Kreisfüllung)
    symbol_color="#FFFFFF",       # Symbol und Erweiterungsebene
    symbol_ext=False,             # optionale Erweiterungsebene einblenden
    animation="none",             # Name einer registrierten Animation
)
```

Die vollständige Beschreibung aller Felder steht in der [API-Referenz](../reference/index.md).

### Farben

Erlaubt ist genau die Form `#RRGGBB`: ein `#` und sechs Hexadezimalziffern, Groß- oder
Kleinschreibung beliebig. Intern wird großgeschrieben (`"#103c85"` → `"#103C85"`), daher
gelten beide Schreibweisen als **dasselbe** Aussehen.

Abgelehnt werden – mit `InvalidAppearanceError` und einer lesbaren Meldung – unter anderem
Kurzformen (`#FFF`), Formen mit Alpha (`#80FFFFFF`), Farbnamen (`"red"`), fehlendes `#`,
Leerzeichen am Anfang oder Ende und Nicht-Strings. Es gibt keine stillen Ersatzfarben.

Eine Farbe lässt sich vorab prüfen:

```python
from dynamic_icon_engine import InvalidAppearanceError, normalize_hex_color

normalize_hex_color("#103c85")        # -> "#103C85"
try:
    normalize_hex_color("red")
except InvalidAppearanceError as exc:
    print(exc)
```

`InvalidAppearanceError` ist zugleich ein `ValueError`.

### `symbol_ext` – die Erweiterungsebene

Ein Grafikset kann neben dem Symbol eine optionale Erweiterungsebene enthalten (z. B. einen
Balken, einen Punkt oder ein Zusatzzeichen). Mit `symbol_ext=True` wird sie in der Symbolfarbe
eingeblendet. Enthält das Grafikset zusätzlich eine Freistellmaske
(`symbol_ext_clearance`), wird diese aus dem Symbol ausgeschnitten, damit zwischen Symbol und
Erweiterung ein trennender Spalt entsteht – beide haben ja dieselbe Farbe. Das mitgelieferte
Standard-Grafikset enthält beide Ebenen.

- `symbol_ext` muss ein echtes `bool` sein (`1` wird abgelehnt).
- `symbol_ext=True` ist ein Fehler, wenn das Grafikset keine Erweiterungsebene hat oder das
  Kreisprofil verwendet wird.

Wie Sie solche Ebenen selbst erstellen, zeigt [Grafiksets](grafiksets.md).

### `animation`

Name einer im Controller registrierten Animation oder `"none"` (statisch, voll deckend, kein
Timer). Unbekannte Namen lehnt `set_appearance` mit `InvalidAppearanceError` ab. Siehe
[Animationen](animationen.md).

## Klassisches Quadrat und Kreisprofil

Der `IconRenderer` kennt zwei Formen.

**Klassisches Quadrat (Standard):** Ein vollflächiges Quadrat in der Hintergrundfarbe – ohne
Rundung und ohne Rand, bei 16 px also exakt 16 × 16 Pixel – und darauf das Symbol des
Grafiksets in der Symbolfarbe.

```python
from dynamic_icon_engine import IconRenderer

renderer = IconRenderer()                       # Standard-Grafikset
renderer = IconRenderer(mein_grafikset)          # eigenes Grafikset
```

**Kreisprofil (`CircleProfile`, seit 0.2.0):** Ein farbiger Kreis auf transparentem Grund,
optional mit einer Kontur. Es wird kein Symbol gezeichnet und kein Grafikset geladen.

```python
from dynamic_icon_engine import CircleProfile, IconController, IconRenderer

renderer = IconRenderer(profile=CircleProfile())                          # ohne Kontur
renderer = IconRenderer(profile=CircleProfile("#20242A"))                 # Kontur 1 px
renderer = IconRenderer(profile=CircleProfile("#20242A", border_width=2)) # Kontur 2 px
controller = IconController(renderer=renderer)
```

Eigenschaften des Kreisprofils:

- Der Kreis hat einen Abstand zum Rand von einem Achtel der Kantenlänge, mindestens 2 Pixel.
- Die Konturbreite gilt in Pixeln der jeweiligen Icongröße und muss eine positive Ganzzahl
  sein; die Konturfarbe wird wie alle Farben geprüft.
- Animiert wird nur die Deckkraft der Füllung; die Kontur bleibt voll deckend.
- `symbol_color` muss trotzdem eine gültige Farbe sein, wird aber nicht gezeichnet.
  `symbol_ext=True` ist ungültig.
- Ein Renderer hat entweder ein Grafikset oder ein Kreisprofil, nicht beides
  (`ValueError`). Für das Kreisprofil liefert `renderer.graphic_set` den Wert `None`.

![Klassisches Quadrat mit eigenem Grafikset und Kreisprofil ohne und mit Kontur, in 16 bis 64 px und bei 100, 60 und 20 % Hintergrunddeckkraft](../assets/user-guide/kreisprofil-und-quadrat.png)

*Aufnahme von [examples/circle_profile.py](../../examples/circle_profile.py). Die obere Zeile
verwendet das neutrale Beispiel-Grafikset aus den Beispielen.*

## Größen

Jedes erzeugte `QIcon` enthält Pixmaps in 16, 20, 24, 32, 48, 64, 128 und 256 px
(`DEFAULT_SIZES`). Mit `IconRenderer(sizes=(16, 24, 32))` lässt sich die Liste anpassen. Für
einzelne Bilder (z. B. zum Speichern) gibt es `render_image(appearance, size)`; diese
Funktion benötigt keine Qt-Anwendung – siehe
[examples/headless_render.py](../../examples/headless_render.py).

Weiter mit [Animationen](animationen.md).
