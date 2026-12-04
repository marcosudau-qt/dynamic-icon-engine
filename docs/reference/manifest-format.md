# Referenz: Ressourcenformat Grafikset-Manifest

Quelle: `_read_manifest`, `GraphicSet.load` in
[`src/dynamic_icon_engine/graphic_set.py`](../../src/dynamic_icon_engine/graphic_set.py) ·
Beispiel: [`resources/default/manifest.json`](../../src/dynamic_icon_engine/resources/default/manifest.json) ·
Tests: `test_broken_resources_give_readable_errors` in
[`tests/test_graphic_set.py`](../../tests/test_graphic_set.py) ·
Zurück zur [Übersicht](index.md)

Ein Grafikset-Verzeichnis enthält `manifest.json` (UTF-8, JSON-Objekt) und flache PNG-Dateien
(oder andere von `QImage.fromData` lesbare Formate) mit Alphakanal.

## Felder (Formatversion 1)

| Schlüssel | Pflicht | Typ | Regel / Wirkung |
|---|---|---|---|
| `format` | ja | `str` | exakt `"dynamic-icon-engine.graphic-set"` |
| `format_version` | ja | Zahl | exakt `1` (Vergleich mit `==`; auch `1.0` und `true` werden angenommen) |
| `name` | nein | beliebig | → `GraphicSet.name` über `str(...)`; Default `"unnamed"` |
| `description` | nein | beliebig | → `GraphicSet.description` über `str(...)`; Default `""` |
| `safety_margin` | nein | Zahl | `[0, 0.25)`, Default `0.0625`; sonst `GraphicSetError` |
| `layers` | ja | Objekt | Schlüssel nur `symbol`, `symbol_ext`, `symbol_ext_clearance`; `symbol` Pflicht; `symbol_ext_clearance` nur mit `symbol_ext` |
| `layers.<ebene>.file` | ja | `str` | Mastermaske; einfacher relativer Dateiname |
| `layers.<ebene>.sizes` | nein | Objekt | Größe (ASCII-Dezimalziffern `0-9`, `>= 1`) → Dateiname einer handoptimierten Maske exakt dieser Größe |
| weitere Schlüssel | nein | beliebig | werden ignoriert (das Standardset nutzt `provenance`, siehe unten) |

Dateinamen (`file` und Werte in `sizes`): nicht leer, kein absoluter Pfad, kein `..`, kein `:`,
kein Unterverzeichnis (`/` oder `\`). Verstöße → `GraphicSetError`
(„muss ein einfacher relativer Dateiname sein“).

Bildregeln: siehe [`GraphicSet`](graphic-set.md#graphicset) – gleiche Mastergröße aller Ebenen,
Alphakanal, keine leere Maske; größenspezifische Masken haben genau `size × size` Pixel und
werden unverändert benutzt.

Beispiel (minimal, nur Symbol):

```json
{
  "format": "dynamic-icon-engine.graphic-set",
  "format_version": 1,
  "name": "mein-set",
  "layers": { "symbol": { "file": "symbol.png" } }
}
```

## Mitgeliefertes Standardset

`src/dynamic_icon_engine/resources/default/` (16 Dateien, ca. 33 kB): `manifest.json`, je Ebene
eine 512 × 512-Mastermaske und handoptimierte Masken für 16/20/24/32 px:

`symbol.png`, `symbol_16.png` … `symbol_32.png`, `symbol_ext.png`, `symbol_ext_16.png` …
`symbol_ext_32.png`, `symbol_ext_clearance.png`, `symbol_ext_clearance_16.png` …
`symbol_ext_clearance_32.png`.

Das Feld `provenance` dokumentiert die Ableitung (Werkzeug, Quell-Hashes, Parameter) und wird von
der Engine nicht gelesen. Die ausgelieferten Quellangaben sind neutral (`private-original-…`);
die Originale selbst bleiben privat und sind nicht Teil des Pakets. Zur Lizenz- und
Provenienzentscheidung siehe [Grafikset und Provenienz](../developer-guide/grafikset-provenienz.md).

## Bewusste Toleranzen und behobene Abweichungen

- Größenschlüssel müssen ASCII-Dezimalziffern sein. Unicode-Ziffern (z. B. `"²"` oder `"٢"`)
  werden seit 1.0.0 als `GraphicSetError` abgewiesen (DIE-RV02/A3).
- `name` und `description` werden weiterhin bewusst tolerant mit `str(...)` übernommen (`123`
  wird zu `"123"`); das ist dokumentiert und kein Formatfehler.
