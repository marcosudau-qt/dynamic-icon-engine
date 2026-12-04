# Grafikset und Provenienz

Zurück zum [Leitfaden](index.md) · Referenz: [Grafikset](../reference/graphic-set.md),
[Manifestformat](../reference/manifest-format.md) · Offene Rechtefrage:
[Offene Verträge](offene-vertraege.md)

Dieses Kapitel beschreibt, woraus das mitgelieferte Standardgrafikset besteht, wie es abgeleitet
wird, was über seine Herkunft **belegbar** ist und auf welcher Erklärung des Auftraggebers die
MIT-Freigabe beruht.

## Maskenmodell

Ein Grafikset besteht ausschließlich aus **Alpha-Masken**. Farben, Hintergrund und Animation
kommen vom Renderer; das Set kennt weder Host-Zustände noch Farben. Drei Ebenen sind möglich:

| Ebene | Pflicht | Rolle |
|---|---|---|
| `symbol` | ja | Hauptsymbol |
| `symbol_ext` | nein | Zusatzebene, in Symbolfarbe gezeichnet, wenn `IconAppearance.symbol_ext` wahr ist |
| `symbol_ext_clearance` | nein, nur mit `symbol_ext` | wird beim Einblenden aus `symbol` ausgeschnitten, damit beide Formen trotz gemeinsamer Farbe trennbar bleiben |

Eine Maske ist ein Bild mit Alphakanal; beim Laden wird sie auf ihren Alphakanal reduziert. Die
Geometrie nutzt die **gemeinsame** Alpha-Bounding-Box von `symbol` und `symbol_ext`, skaliert
proportional und zentriert in das Iconquadrat abzüglich Sicherheitsabstand. Die Freistellmaske
beeinflusst die Geometrie nicht. Details und Formeln stehen in der
[Grafikset-Referenz](../reference/graphic-set.md#graphicset).

## Mitgeliefertes Standardset

`src/dynamic_icon_engine/resources/default/` enthält 16 Dateien mit zusammen 33.324 Bytes
(ca. 33 kB): `manifest.json`, je eine 512 × 512-Mastermaske pro Ebene und handoptimierte Masken
für 16, 20, 24 und 32 px.

| Dateien | Inhalt |
|---|---|
| `symbol.png`, `symbol_ext.png`, `symbol_ext_clearance.png` | 512 × 512-Mastermasken |
| `symbol_16/20/24/32.png` | handoptimierte Symbolmasken, exakt 16/20/24/32 px |
| `symbol_ext_16/20/24/32.png` | handoptimierte Erweiterungsmasken |
| `symbol_ext_clearance_16/20/24/32.png` | handoptimierte Freistellmasken |
| `manifest.json` | Format, Ebenen, Sicherheitsabstand und `provenance` |

Die Mastermasken sind bewusst klein und als Laufzeitressource gedacht; die Originale sind
**nicht** Teil des Pakets. `test_default_set_loads_with_all_layers` prüft Ebenen, Mastergröße
und die handoptimierten Größen; `test_default_runtime_resources_are_small_derived_masks` prüft
die Dateiliste, eine Obergrenze von 100 kB und die neutralen Provenienzangaben im Manifest.

## Ableitungswerkzeug

Das Werkzeug [`tools/derive_default_graphic_set.py`](../../tools/derive_default_graphic_set.py)
erzeugt das Standardset aus zwei unveränderten Original-PNGs. Es ist ein Entwicklerwerkzeug und
nicht Teil des Wheels.

Ablauf laut Docstring und Code:

1. Nur den **Alphakanal** der Originale übernehmen; Farbe und Verlauf entfallen.
2. Symbol und Erweiterung gemeinsam auf ihre Alpha-Bounding-Box zuschneiden, quadratisch
   auffüllen und einmalig per Flächenmittelung (`SmoothTransformation`) auf 512 px skalieren.
3. `symbol_ext_clearance` als Dilatation der Erweiterung um 20 Master-Pixel erzeugen.
4. Für 16/20/24/32 px handoptimierte Masken erzeugen: Striche werden in Masterauflösung leicht
   verstärkt (in Zielpixeln ausgedrückt), der Spalt wird breiter; jede Maske wird genau einmal
   auf ihre Zielgröße skaliert. Bei 16–24 px ist der Spalt einseitig (oben rechts am Balken),
   damit die Kreuzung bei Tray-Größe lesbar bleibt.

Die Parameter stehen im Manifest unter `provenance.tuned_sizes` (Verstärkung, Spaltbreite,
`gap_one_sided`) und im Werkzeug (`MASTER = 512`, `MASTER_GAP = 20`, `TUNED`).

```powershell
# Voraussetzung: private Originale, PySide6, QGuiApplication-fähige Umgebung
py -3.12 tools/derive_default_graphic_set.py --source-dir <privater-ordner> `
    --source-symbol <symbol.png> --source-ext <symbol-ext.png> --preview <verzeichnis>
```

**Vorsicht:** Das Werkzeug löscht vor dem Schreiben alle `*.png` im Zielverzeichnis
`src/dynamic_icon_engine/resources/default/` und schreibt sie neu. Es ist kein Build-Schritt für
Endnutzer und sollte nur mit den Originalen und bewusst ausgeführt werden.

### Was hier belegbar ist – und was nicht

Das ausgelieferte Manifest dokumentiert die Quellen nur **neutral** als
`private-original-symbol.png` bzw. `private-original-symbol-ext.png` mit ihren SHA256-Werten,
ferner die gemeinsame Bounding-Box `(305, 216, 643, 797)`, die Mastergröße 512 px und die
Tuning-Parameter. Diese Angaben sind **Provenienz**, keine Laufzeitabhängigkeit; interne
Arbeits- oder Hostpfade werden nicht mehr ausgeliefert.

Der vollständige Ableitungsnachweis der AP01-Prüfung (16/16 Masken bitgenau aus den privaten
Originalen) liegt in der privaten Arbeitsakte. In der öffentlichen Verteilung existiert das
Verzeichnis `quellen/` nicht (es ist per `.gitignore` ausgeschlossen). Deshalb lassen sich die
im Manifest genannten Quell-Hashes allein aus dem Paket **nicht** nachrechnen. Belegbar sind
hier:

- die erzeugten Dateien, ihre Pixelgrößen und die Manifestangaben;
- das Ableitungsverfahren im Werkzeug (mit `--source-dir` für den privaten Ort);
- die Laufzeittests des Standardsets.

## Herkunft und Rechte

Der Auftraggeber hat am 04.12.2026 erklärt, dass die Originalgrafiken **von ihm selbst
gestaltet** wurden und **keine fremden Lizenzpflichten** bestehen. Darauf beruht die
MIT-Freigabe dieses Projekts einschließlich der 15 daraus abgeleiteten Masken:

- Die Originale liegen nicht im Repository, nicht im Wheel und nicht im sdist; sie bleiben
  privat. Das Paket enthält nur die abgeleiteten Alpha-Masken; die Farbinformation der
  Originale wird verworfen.
- `LICENSE` enthält den vollständigen MIT-Text mit `Copyright (c) 2026 marcosudau-vps`;
  `pyproject.toml` nutzt PEP 639 (`license = "MIT"`, `license-files = ["LICENSE"]`).
- Die Masken sind **nicht** als gemeinfrei bezeichnet. Die MIT-Lizenz ist eine Freigabe durch
  den Rechteinhaber, keine Public-Domain-Erklärung.
- Es werden keine zusätzlichen Lizenzen für Qt/PySide6 erfunden; deren eigene Lizenzpflichten
  bleiben beim Weitergeben oder Frozen unberührt.

## Neutralität und Host-Begriffe

Der Kern (`src/dynamic_icon_engine/*.py`) darf keine Host-Fachbegriffe enthalten;
`test_core_has_no_domain_terms` prüft das mit einem festen Wortmuster. Seit 1.0.0 prüft
`test_bundled_manifest_and_resource_names_have_no_domain_terms` zusätzlich das ausgelieferte
Manifest und die Ressourcennamen. Interne Quellpfade und Host-Begriffe sind damit aus dem
öffentlichen Paket entfernt. Das Testlabor (`testlab/`) bleibt bewusst eine Demo mit
Referenzfällen und ist keine Kern-API.

## Eigenes Set statt des Standardsets

Ein Host kann das Standardset vollständig ersetzen, ohne Code zu ändern:

```python
from dynamic_icon_engine import GraphicSet, IconController

graphic_set = GraphicSet.load("C:/pfad/zu/meinem-set")   # Verzeichnis mit manifest.json
controller = IconController(graphic_set)
```

Die Regeln für Dateinamen, Bildtypen, Größen und Sicherheitsabstand stehen im
[Manifestformat](../reference/manifest-format.md). Typische Fehler (fehlende Datei, defektes
PNG, kein Alphakanal, Größenkonflikt, Pfadausbruch) werden als `GraphicSetError` mit lesbarer
Meldung gemeldet. Für eingefrorene Anwendungen müssen die Ressourcen mitgenommen werden; siehe
[Grafikset-Referenz](../reference/graphic-set.md#default_graphic_set_location).

## Prüfungen zu diesem Kapitel

| Aussage | Beleg |
|---|---|
| Standardset lädt mit allen Ebenen und Größen | `test_default_set_loads_with_all_layers` |
| Laufzeitressourcen sind klein und abgeleitet | `test_default_runtime_resources_are_small_derived_masks` |
| Sicherheitsabstand wird je Größe eingehalten | `test_symbol_is_large_but_keeps_safety_margin`, `test_safety_margin_is_one_pixel_at_16` |
| Freistellmaske erzeugt einen sichtbaren Spalt, Erweiterung bleibt sichtbar | `test_clearance_cuts_gap_into_symbol_but_extension_is_visible` |
| Gemeinsame Geometrie und Ausrichtung | `test_custom_neutral_shape_is_centered_and_layers_stay_aligned` |

Die Tests prüfen die **Wirkung** der Masken, nicht die Rechte an den Originalen und nicht die
Reproduzierbarkeit der Quell-Hashes.
