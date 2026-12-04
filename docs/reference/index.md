# Referenz – Dynamic Icon Engine

*English summary: API and format reference of `dynamic_icon_engine` 1.0.0 (German). Every entry
is checked against `src/` and `tests/` by [`tools/check_reference.py`](tools/check_reference.py)
using [`api_inventory.json`](api_inventory.json).*

Stand: Quellbasis 1.0.0 (lokal qualifizierter Kandidat, **nicht** veröffentlicht).
Paketname `dynamic-icon-engine`, Importname `dynamic_icon_engine`, Python `>=3.12`,
`PySide6>=6.8,<7`.

Weitere Dokumente: [Entwicklerleitfaden](../developer-guide/index.md) (Architektur, Abläufe,
Invarianten) · [Anwenderhandbuch](../user-guide/index.md) · [README](../../README.md)

## Stabilitätsstufen

| Stufe | Bedeutung |
|---|---|
| `public` | in `dynamic_icon_engine.__all__`; dokumentierter Vertrag dieser Version |
| `submodule` | ohne Unterstrich in einem Submodul importierbar, aber nicht in `__all__`; Wert dokumentiert, **keine** Stabilitätszusage |
| `internal` | Implementierungsdetail ohne Unterstrich, genutzt von Werkzeugen/Tests; kann sich jederzeit ändern |
| `demo` | Testlabor `dynamic_icon_engine.testlab`; Demonstration, kein Vertrag |
| `data` | mitgelieferte Laufzeitressourcen (`dynamic_icon_engine.resources`) |

Namen mit führendem Unterstrich sind privat und nicht aufgeführt. Hosts sollten ausschließlich
aus dem Paket importieren (`from dynamic_icon_engine import …`). Die Submodule selbst
(`appearance`, `animation`, …) gelten als Stufe `submodule`: ihre Aufteilung ist keine Zusage.

## Öffentliche Exporte (`__all__`, 28 Namen)

| Name | Art | Modul | Referenz |
|---|---|---|---|
| `IconAppearance` | Klasse (frozen dataclass) | `appearance` | [appearance](appearance.md#iconappearance) |
| `normalize_hex_color` | Funktion | `appearance` | [appearance](appearance.md#normalize_hex_color) |
| `ANIMATION_NONE` | Konstante `"none"` | `appearance` | [appearance](appearance.md#animation_none) |
| `AnimationDefinition` | Klasse (frozen dataclass) | `animation` | [animation](animation.md#animationdefinition) |
| `validate_animation_definition` | Funktion | `animation` | [animation](animation.md#validate_animation_definition) |
| `AnimationSample` | `NamedTuple` | `animation` | [animation](animation.md#animationsample) |
| `sample_animation` | Funktion | `animation` | [animation](animation.md#sample_animation) |
| `next_update_delay_ms` | Funktion | `animation` | [animation](animation.md#next_update_delay_ms) |
| `total_duration_ms` | Funktion | `animation` | [animation](animation.md#total_duration_ms) |
| `TRANSITION_SMOOTH`, `TRANSITION_STEP` | Konstanten | `animation` | [animation](animation.md#transition_smooth-transition_step) |
| `GENERIC_PRESETS` | Mapping (schreibgeschützt) | `animation` | [animation](animation.md#generic_presets) |
| `AnimationRegistry` | Klasse | `animation` | [animation](animation.md#animationregistry) |
| `GraphicSet` | Klasse | `graphic_set` | [graphic-set](graphic-set.md#graphicset) |
| `LAYER_SYMBOL`, `LAYER_SYMBOL_EXT`, `LAYER_SYMBOL_EXT_CLEARANCE` | Konstanten | `graphic_set` | [graphic-set](graphic-set.md#layer_symbol-layer_symbol_ext-layer_symbol_ext_clearance) |
| `default_graphic_set_location` | Funktion | `graphic_set` | [graphic-set](graphic-set.md#default_graphic_set_location) |
| `IconRenderer` | Klasse | `renderer` | [renderer](renderer.md#iconrenderer) |
| `CircleProfile` | Klasse (frozen dataclass) | `renderer` | [renderer](renderer.md#circleprofile) |
| `DEFAULT_SIZES` | Konstante | `renderer` | [renderer](renderer.md#default_sizes) |
| `opacity_to_alpha` | Funktion | `renderer` | [renderer](renderer.md#opacity_to_alpha) |
| `IconController` | Klasse (`QObject`) | `controller` | [controller](controller.md#iconcontroller) |
| `DynamicIconEngineError` | Ausnahme | `errors` | [errors](errors.md#dynamiciconengineerror) |
| `InvalidAppearanceError` | Ausnahme | `errors` | [errors](errors.md#invalidappearanceerror) |
| `InvalidAnimationError` | Ausnahme | `errors` | [errors](errors.md#invalidanimationerror) |
| `GraphicSetError` | Ausnahme | `errors` | [errors](errors.md#graphicseterror) |
| `__version__` | Konstante | `_version` | [unten](#__version__) |

### `__version__`

`dynamic_icon_engine.__version__` ist ein String aus `_version.py` und stimmt im Quellstand mit
`version` in `pyproject.toml` überein. Kein Test gleicht beide ab. Die Versionsnummer einer
Veröffentlichung legt der Auftraggeber fest; diese Referenz nennt bewusst keine.

## Module und Ressourcen

| Modul / Paket | Stufe | Referenz |
|---|---|---|
| `dynamic_icon_engine` | `public` | diese Seite |
| `dynamic_icon_engine.appearance` | `submodule` | [appearance.md](appearance.md) |
| `dynamic_icon_engine.animation` | `submodule` | [animation.md](animation.md) |
| `dynamic_icon_engine.graphic_set` | `submodule` | [graphic-set.md](graphic-set.md) |
| `dynamic_icon_engine.renderer` | `submodule` | [renderer.md](renderer.md) |
| `dynamic_icon_engine.controller` | `submodule` | [controller.md](controller.md) |
| `dynamic_icon_engine.errors` | `submodule` | [errors.md](errors.md) |
| `dynamic_icon_engine._version` | `internal` | [`__version__`](#__version__) |
| `dynamic_icon_engine.resources` (+ `default/`) | `data` | [manifest-format.md](manifest-format.md) |
| `dynamic_icon_engine.testlab` (`__main__`, `palette`, `window`) | `demo` | [testlab.md](testlab.md) |

Ressourcenformate: [Grafikset-Manifest](manifest-format.md). Konfiguration erfolgt ausschließlich
über Konstruktorparameter; es gibt keine Umgebungsvariablen oder Konfigurationsdateien der
Engine. (`DIE_TEST_NATIVE=1` und `QT_QPA_PLATFORM` betreffen nur die Testsuite, siehe
[Testlabor und Werkzeuge](../developer-guide/testlab-werkzeuge.md).)

## Signale und Ereignisse

| Quelle | Signal | Referenz |
|---|---|---|
| `IconController` | `iconChanged(QIcon)` | [controller](controller.md#signale) |
| `IconController` | `animationFinished()` | [controller](controller.md#signale) |

Weitere Ereignisse gibt es nicht; Renderer, Registry und Grafikset sind passive Objekte.

## Prüfskript

[`tools/check_reference.py`](tools/check_reference.py) gleicht [`api_inventory.json`](api_inventory.json)
deterministisch mit dem Quelltext ab. Es nutzt nur die Standardbibliothek (`ast`, `json`),
importiert die Engine nicht und braucht daher weder PySide6 noch eine Grafikumgebung.

```powershell
py -3.12 docs/reference/tools/check_reference.py            # Bericht, Exitcode 0/1
py -3.12 docs/reference/tools/check_reference.py --strict   # Warnungen zählen als Fehler (für CI)
py -3.12 docs/reference/tools/check_reference.py --json     # maschinenlesbarer Abdeckungsbericht
py -3.12 docs/reference/tools/check_reference.py --skeleton # in src/ gefundene Exporte (Pflegehilfe)
```

Exitcodes: `0` konsistent (Warnungen erlaubt, außer mit `--strict`), `1` Abweichung, `2`
Eingabe- oder Aufruffehler.

Geprüft wird:

1. `__all__` ist exakt die Menge der Inventareinträge mit `"exported": true`, Herkunftsmodul stimmt.
2. Art, Signatur (Parameternamen, -arten, Annotationen, Defaults), Rückgabeannotation, Wert von
   Konstanten, Basisklassen, Dataclass-Felder, öffentliche Methoden/Eigenschaften/Qt-Signale und
   die Werte von `GENERIC_PRESETS`.
3. Jeder öffentliche Modulname (ohne Unterstrich) der Kernmodule ist exportiert oder mit Stufe
   `submodule`/`internal` klassifiziert und dokumentiert.
4. Manifestformat: Konstanten, gelesene/ignorierte Schlüssel, Dateien des Standardsets.
5. Optionen des Testlabors und Konsolenskript aus `pyproject.toml`.
6. Jeder Referenzanker existiert; jeder öffentliche Mitgliedsname steht im zugehörigen Dokument.
7. Testbeleg: welche Testdateien ein Symbol bzw. Mitglied erwähnen. Fehlender Beleg muss im
   Inventar als `test_gap` mit Begründung stehen; ein behaupteter Gap, der keiner ist, ist ein Fehler.
8. Relative Links in `docs/developer-guide/` und `docs/reference/` (Datei und Überschriftenanker).
   Ziele anderer Arbeitspakete (`pending_link_targets`) erzeugen nur eine Warnung.

Grenzen: Der Prüfskript zählt **textuelle Erwähnungen** in `tests/test_*.py`; er ersetzt keine
semantische Abdeckung. Für die früheren Lücken prüfen die genannten Tests das Verhalten
tatsächlich; die Testsuite bleibt der Beleg, nicht der Prüfskript-Zähler.

Pflege bei API-Änderungen: Änderung in `src/` → `--skeleton` ausgeben → Inventar und
Referenzseite anpassen → Skript muss mit Exitcode `0` enden.

## Abdeckung und Lücken

Stand dieses Dokuments (Ausgabe des Prüfskripts auf Basis 1.0.0):

- 28/28 Exporte dokumentiert und gegen den Quelltext geprüft; 28/28 mit Testbeleg.
- 52/52 öffentliche Mitglieder mit Testbeleg. Die früheren 13 `test_gap`-Einträge wurden durch
  echte semantische Tests in `tests/test_public_contracts.py` ersetzt.
- 16 nicht exportierte Modulnamen klassifiziert (9 `submodule`, 7 `internal`).
- Der Prüfskript-Lauf ist Exitcode `0` auch mit `--strict` (keine offenen
  `pending_link_targets`).

Offene oder nicht belegte Verträge und nachgewiesene Abweichungen stehen gesammelt in
[Offene Verträge](../developer-guide/offene-vertraege.md).
