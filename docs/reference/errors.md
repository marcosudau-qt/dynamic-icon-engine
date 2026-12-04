# Referenz: Fehler (`errors`)

Quelle: [`src/dynamic_icon_engine/errors.py`](../../src/dynamic_icon_engine/errors.py) ·
Zurück zur [Übersicht](index.md)

```text
Exception
└── DynamicIconEngineError
    ├── InvalidAppearanceError   (zusätzlich ValueError)
    ├── InvalidAnimationError    (zusätzlich ValueError)
    └── GraphicSetError
```

Fehlermeldungen sind deutschsprachig und für Menschen gedacht; ihr Wortlaut ist **kein** Vertrag
(Tests prüfen nur Teilzeichenketten).

## `DynamicIconEngineError`

Basisklasse aller engine-spezifischen Fehler. `except DynamicIconEngineError` fängt alle drei
Unterklassen (so nutzt es das Testlabor).

## `InvalidAppearanceError`

Erbt von `DynamicIconEngineError` und `ValueError`. Ungültiges `IconAppearance` oder Feld:
Farbformat, Typ von `symbol_ext`, leerer/falscher Animationsname, nicht registrierte Animation
(`IconController.set_appearance`), `symbol_ext=True` ohne passende Ebene. Auch
`CircleProfile(border_color=…)` mit ungültiger Farbe. Der Controller behält bei diesem Fehler
seinen letzten gültigen Zustand.

## `InvalidAnimationError`

Erbt von `DynamicIconEngineError` und `ValueError`. Ungültige `AnimationDefinition`,
ungültiger/reservierter/unbekannter Animationsname in der `AnimationRegistry`,
`IconController.replay()` für eine nicht mehr registrierte Animation.

## `GraphicSetError`

Erbt nur von `DynamicIconEngineError`. Grafikset nicht ladbar oder unbrauchbar: fehlende oder
nicht lesbare Datei, defektes Bild, kein Alphakanal, leere Maske, Größenkonflikt, ungültiges
Manifest, unsicherer Dateiname (absolut, `..`, Laufwerksangabe, Unterverzeichnis), unzulässiger
`safety_margin`, Icongröße zu klein für den Sicherheitsabstand.

## Fehler außerhalb der Hierarchie

Der Modul-Docstring von `errors.py` beschreibt seit 0.2.1 ausdrücklich, dass **nicht** jeder
bewusst ausgelöste Fehler von `DynamicIconEngineError` abstammt. Programmier- und
Umgebungsfehler verwenden die eingebauten Typen:

| Auslöser | Typ |
|---|---|
| `CircleProfile(border_width=…)` ungültig | `ValueError` |
| `IconRenderer(...)`: falscher Typ für `graphic_set`/`profile` | `TypeError` |
| `IconRenderer(...)`: `graphic_set` und `profile` zugleich; ungültige `sizes`; ungültiges `max_cached_icons` | `ValueError` |
| `render_image`/`render_icon`: `background_opacity` oder `size` ungültig | `ValueError` |
| `render_icon` ohne `QGuiApplication` oder außerhalb des GUI-Threads | `RuntimeError` |
| `IconController(...)` ohne `QGuiApplication`, außerhalb des GUI-Threads; Methodenaufruf aus anderem Thread | `RuntimeError` |
| `IconController(...)`: `frame_interval_ms` ungültig; `graphic_set` widerspricht `renderer` | `ValueError` |

Behobene Randfälle (0.2.1): Falsche Bildtypen im `GraphicSet`-Konstruktor und Unicode-Ziffern
als Größenschlüssel im Manifest ergeben jetzt `GraphicSetError`; `unhashable in
AnimationRegistry` liefert `False` statt `TypeError` (DIE-RV02/A3/A5/A6).

Empfehlung für Hosts: Argumentfehler beim Aufbau (`ValueError`/`TypeError`/`RuntimeError`) als
Programmierfehler behandeln; zur Laufzeit wechselnde Eingaben (Farben, Animationsnamen,
austauschbare Grafiksets) über `DynamicIconEngineError` abfangen.
