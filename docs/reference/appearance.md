# Referenz: Erscheinungsbild (`appearance`)

Quelle: [`src/dynamic_icon_engine/appearance.py`](../../src/dynamic_icon_engine/appearance.py) ·
Tests: [`tests/test_appearance.py`](../../tests/test_appearance.py) ·
Zurück zur [Übersicht](index.md)

Das Modul beschreibt den einzigen fachlichen Eingang der Engine: *wie* ein Icon aussieht.
Warum ein Host ein bestimmtes Aussehen wählt, bleibt außerhalb der Engine.

## `IconAppearance`

```python
@dataclass(frozen=True)
class IconAppearance:
    background_color: str
    symbol_color: str
    symbol_ext: bool = False
    animation: str = "none"
```

Unveränderliche Datenklasse (`frozen=True`), Vergleich und Hash über alle vier Felder.
Die Feldnamen sind Teil des Vertrags.

| Feld | Typ | Default | Bedeutung |
|---|---|---|---|
| `background_color` | `str` | – (Pflicht) | Farbe der Hintergrundfläche (Quadrat bzw. Kreisfüllung), `#RRGGBB` |
| `symbol_color` | `str` | – (Pflicht) | Farbe von Symbol und Erweiterungsebene, `#RRGGBB`; im Kreisprofil nicht gezeichnet |
| `symbol_ext` | `bool` | `False` | blendet die Ebene `symbol_ext` ein; muss echt `bool` sein (`1` ist ungültig) |
| `animation` | `str` | `"none"` | Name einer in der `AnimationRegistry` des Controllers registrierten Animation |

**Wichtig:** Der Konstruktor validiert **nicht**. `IconAppearance("red", "#FFF")` lässt sich
erzeugen; abgelehnt wird der Wert erst von `IconRenderer.validate()`, `IconRenderer.render_image()`,
`IconRenderer.render_icon()` oder `IconController.set_appearance()` mit
[`InvalidAppearanceError`](errors.md#invalidappearanceerror).

Validierungsregeln (beim Rendern bzw. Setzen):

| Prüfung | Stelle | Fehler |
|---|---|---|
| Objekt ist `IconAppearance` | `normalize_appearance_colors` | `InvalidAppearanceError` |
| beide Farben gemäß [`normalize_hex_color`](#normalize_hex_color) | dito | `InvalidAppearanceError` |
| `symbol_ext` ist `bool` | dito | `InvalidAppearanceError` |
| `animation` ist nicht-leerer `str` | dito | `InvalidAppearanceError` |
| `symbol_ext=True` nur, wenn das Grafikset die Ebene hat bzw. kein Kreisprofil aktiv ist | `IconRenderer.validate` | `InvalidAppearanceError` |
| `animation` ist in der Registry des Controllers registriert | `IconController.set_appearance` | `InvalidAppearanceError` |

Ergebnis der Validierung ist eine Kopie mit großgeschriebenen Farben. Zwei Erscheinungsbilder, die
sich nur in der Groß-/Kleinschreibung der Farben unterscheiden, gelten für den Controller als
identisch.

Belege: `test_contract_fields_and_defaults_are_exact`, `test_normalize_appearance_checks_all_fields`
(`tests/test_appearance.py`), `test_invalid_input_keeps_last_valid_state` (`tests/test_controller.py`).

## `normalize_hex_color`

```python
normalize_hex_color(value: object, *, field: str = "color") -> str
```

Prüft eine RGB-Farbe und gibt die kanonische Form zurück.

- Akzeptiert genau `#` plus sechs Hexadezimalziffern, Groß-/Kleinschreibung egal
  (regulärer Ausdruck `#[0-9A-Fa-f]{6}`, vollständig passend).
- Rückgabe in Großbuchstaben: `"#103c85"` → `"#103C85"`.
- Abgelehnt mit [`InvalidAppearanceError`](errors.md#invalidappearanceerror): `#RGB`,
  `#AARRGGBB`, Farbnamen, fehlendes `#`, umgebende Leerzeichen oder Zeilenumbrüche,
  Nicht-Strings. Es gibt keine stillen Ersatzfarben.
- `field` erscheint nur in der Fehlermeldung (z. B. `background_color: ungültige Farbe …`).

Belege: `test_valid_colors_are_normalized_to_upper_case`, `test_invalid_colors_raise_without_fallback`.

## `ANIMATION_NONE`

```python
ANIMATION_NONE = "none"
```

Reservierter Animationsname: statischer, voll deckender Hintergrund, kein Timer. Er ist in jeder
[`AnimationRegistry`](animation.md#animationregistry) vorhanden und kann weder registriert noch
entfernt werden.

## Nicht exportierte Modulnamen

Diese Namen sind über `dynamic_icon_engine.appearance` erreichbar, aber **kein** zugesagter Teil
der API (Status `internal` im [Inventar](api_inventory.json)):

| Name | Zweck |
|---|---|
| `hex_to_rgb(value: str) -> tuple[int, int, int]` | validiert per `normalize_hex_color` und zerlegt in `(r, g, b)`; vom Renderer genutzt |
| `normalize_appearance_colors(appearance: object) -> IconAppearance` | Typ-, Farb-, `symbol_ext`- und Namensprüfung (siehe Tabelle oben); vom Renderer genutzt |
