# Offene Verträge und Befunde

Zurück zum [Leitfaden](index.md) · Referenz: [Fehler](../reference/errors.md),
[Controller](../reference/controller.md), [Grafikset](../reference/graphic-set.md)

Dieses Kapitel sammelt, was die Dokumentation **nicht** zusagt, was früher zwischen Docstring
und Verhalten abwich und was vor einer Veröffentlichung zu entscheiden war. Der Stand ist
0.2.1: Die in der unabhängigen Prüfung gefundenen Produktabweichungen A1–A7 sind behoben,
A8/A9 sind bewusst dokumentierte Toleranzen, A10 ist mit der neuen README erledigt.

## Lesart

- **Behoben** heißt: mit der öffentlichen API und einem Regressionstest auf 0.2.1 belegt.
- **Entscheidung** heißt: bewusst so belassen und hier begründet, kein Defekt.
- **Nicht zugesagt** heißt: Es gibt keine API-Zusage; Host oder spätere Version entscheiden.

Die Stabilitätsstufen der Namen (`public`, `submodule`, `internal`, `demo`, `data`) stehen in der
[Referenzübersicht](../reference/index.md#stabilitätsstufen). Nur `public` ist ein Vertrag dieser
Version.

## Nachgewiesene Abweichungen

### A1 – `render_image` mit zu kleiner Größe beendet den Prozess (behoben)

Bis 0.2.0 löste `IconRenderer.render_image(appearance, size)` bei einer für den
Sicherheitsabstand zu kleinen Größe (mit dem Standardset und `safety_margin = 1/16` also
`1` und `2`) eine fangbare `GraphicSetError` aus, **während** ein `QPainter` auf dem Zielbild
aktiv war. Beim Freigeben des Bildes konnte der Prozess danach mit einem Qt-Fatal-Fehler
(`0xC0000409`) abbrechen.

In 0.2.1 wird die Vordergrundmaske vor dem Öffnen des `QPainter` aufgelöst; alle
Paint-Device-Freigaben erfolgen über `try/finally`, und ein fehlgeschlagenes `QImage` wird vor
dem Painter erkannt. Größen `1`/`2` liefern weiterhin eine klare `GraphicSetError`, aber ohne
Prozessabbruch. Es gibt keine pauschale Mindestgröße: Mit `safety_margin = 0` sind auch
1–2 px zulässig. Gültige Bilder bleiben pixelgleich.

- **Beleg:** `tests/test_invalid_sizes_subprocess.py` (echte Exitcodes in getrennten
  Prozessen, mehrfach), `tests/test_renderer.py`, `tests/test_circle_profile.py`.
- **Status:** behoben in 0.2.1 (DIE-RV01).

### A2 – Identisches `set_appearance` nach Entfernen der Animation (behoben)

Bis 0.2.0 prüfte `IconController.set_appearance()` zuerst die Registry und erst danach die
Identität. Wurde die Animation eines aktiven Zustands entfernt, warf ein erneutes Setzen
**desselben** Zustands `InvalidAppearanceError` statt `False` zu liefern.

Seit 0.2.1 ist der Identitätsvergleich vorgeschaltet: Ein unveränderter (normalisierter)
Zustand ist immer ein No-op (`False`), auch wenn seine Animation inzwischen abgemeldet wurde;
die laufende Animation verwendet weiterhin ihren Definitions-Snapshot. Ein **geänderter**
Zustand mit unbekannter Animation wirft weiterhin `InvalidAppearanceError`.

- **Beleg:** `test_identical_set_appearance_after_unregister_is_a_noop`.
- **Status:** behoben in 0.2.1 (DIE-RV02/A2).

### A3 – Unicode-Ziffer als Manifestgröße (behoben)

`_read_manifest` akzeptierte Größen, für die `str(size_text).isdigit()` wahr ist, und rief
danach `int(size_text)` auf. Zeichen wie `"²"` bestehen `isdigit()`, aber nicht `int()`.
Seit 0.2.1 werden Größen explizit als ASCII-Dezimalziffern geprüft; Unicode-Ziffern und andere
Schlüssel ergeben `GraphicSetError` statt `ValueError`.

- **Beleg:** `test_manifest_rejects_non_ascii_or_non_positive_size_keys`.
- **Status:** behoben in 0.2.1 (DIE-RV02/A3).

### A4 – `errors.py`-Docstring (behoben)

Der Modul-Docstring behauptete, *alle* bewusst ausgelösten Fehler stammten von
`DynamicIconEngineError` ab. Der Docstring beschreibt jetzt ausdrücklich die Domänenhierarchie
und die zusätzlichen eingebauten `ValueError`/`TypeError`/`RuntimeError` für Programmier- und
Umgebungsfehler. Die Exception-Klassen selbst bleiben unverändert (kein API-Bruch).

- **Beleg:** `docs/reference/errors.md`, `test_dynamic_icon_engine_error_is_the_common_domain_base`.
- **Status:** behoben in 0.2.1 (DIE-RV02/A4).

### A5 – Falsche Bildtypen im `GraphicSet`-Konstruktor (behoben)

`GraphicSet(symbol=None)` endete bis 0.2.0 mit `KeyError`, ein Nicht-`QImage` mit
`AttributeError`. Seit 0.2.1 prüfen `_to_mask` und der Konstruktor den Typ und melden
`GraphicSetError` („QImage erwartet“). Leere `QImage`-Objekte melden weiterhin „Bild ist leer“.

- **Beleg:** `test_graphic_set_symbol_wrong_type_raises_graphic_set_error`,
  `test_graphic_set_optional_wrong_type_raises_graphic_set_error`.
- **Status:** behoben in 0.2.1 (DIE-RV02/A5).

### A6 – `in` mit nicht hashbarem Wert (behoben)

`AnimationRegistry.__contains__` prüft seit 0.2.1 zuerst `isinstance(name, str)` und liefert für
Listen, Dicts und andere nicht hashbare Werte `False` statt `TypeError`. `get()` wirft für
ungültige Namen weiterhin `InvalidAnimationError`.

- **Beleg:** `test_registry_contains_returns_false_for_unhashable_and_foreign_values`.
- **Status:** behoben in 0.2.1 (DIE-RV02/A6).

### A7 – `max_cached_icons=True` (behoben)

`IconRenderer` lehnt `bool` jetzt ausdrücklich ab (`ValueError`) und bleibt damit konsistent zu
`sizes`, `period_ms`, `repetitions`, `hold_max_ms` und den Grafikset-Größen.

- **Beleg:** `test_renderer_rejects_bool_cache_limit`.
- **Status:** behoben in 0.2.1 (DIE-RV02/A7).

### A8 – `name` und `description` werden nicht typgeprüft (Entscheidung)

Der `GraphicSet`-Konstruktor wandelt beide Felder mit `str(...)` um. Aus `123` wird `"123"`;
ein Manifestwert beliebigen Typs wird akzeptiert. Das ist bewusst tolerant und bleibt so, weil
eine strenge Typprüfung ein unnötiger API-Bruch für reine Anzeigetexte wäre.

- **Status:** Entscheidung (DIE-RV02/A8).

### A9 – Keine Mindestperiode in der Engine (Entscheidung)

`AnimationDefinition(period_ms=1)` ist gültig. Die Engine erzwingt nur `period_ms > 0`; das
Testlabor begrenzt seine Eingabe auf `200 … 20000 ms`. Eine sehr kurze Periode kann sichtbar
flackern; die Verantwortung liegt beim Host. Eine Engine-Mindestperiode würde bestehende
Konfigurationen brechen und ist nicht Teil des Vertrags.

- **Status:** Entscheidung (DIE-RV02/A9).

### A10 – README widersprach dem Kreisprofil (behoben)

Die frühere README nannte „keine Kontur-Option“, obwohl `CircleProfile` seit 0.2.0 eine
optionale Kontur (`border_color`, `border_width`) besitzt. Die mit AP02 integrierte README
beschreibt die Kontur korrekt; der Widerspruch ist damit erledigt.

- **Status:** behoben durch Integration (DIE-RV02/A10).

## Dokumentationsstand

- Die [Fehlerreferenz](../reference/errors.md#fehler-außerhalb-der-hierarchie) beschreibt die
  Domänenhierarchie und die bewusst eingebauten Fehlertypen; der Docstring von `errors.py`
  stimmt damit überein (A4).
- Das [Manifestformat](../reference/manifest-format.md#bewusste-toleranzen-und-behobene-abweichungen)
  dokumentiert die ASCII-Größenschlüssel (A3) und die tolerante `name`/`description`-Behandlung
  (A8).
- Die [Renderer-Referenz](../reference/renderer.md#iconrenderer) dokumentiert die sichere
  Größenprüfung (A1) und die `bool`-Ablehnung der Cachegrenze (A7).
- Die [Controller-Referenz](../reference/controller.md#iconcontroller) dokumentiert den
  vorgeschalteten Identitätsvergleich (A2).

## Nicht zugesagte Bereiche

Diese Punkte sind bewusst **kein** Vertrag dieser Version:

| Bereich | Was nicht zugesagt ist |
|---|---|
| Submodule | Aufteilung und Reihenfolge der Module; `submodule`-Namen können sich ändern |
| `internal`-Namen | `hex_to_rgb`, `normalize_appearance_colors`, `safety_margin_px`, `alpha_bounds`, `alpha_values`, `place_mask`; nur für Tests/Werkzeuge |
| Testlabor | `TestLabWindow`, `ColorField`, `ComparisonView`, `palette.*`; Demo, kein API |
| Fehlertexte | Wortlaut der deutschen Meldungen; Tests prüfen nur Teilzeichenketten |
| Qt-Vererbung | geerbte `QObject`-Mitglieder wie `setParent`, `deleteLater`, `blockSignals` |
| Plattform | wie Windows Taskleiste/Alt-Tab Fenstericons übernimmt und skaliert |
| Nebenläufigkeit | Thread-Sicherheit von `GraphicSet`, `AnimationRegistry` und `IconRenderer`-Instanzen |
| Optik | Farbwahrnehmung, Farbfehlsichtigkeit, subjektive Lesbarkeit |
| Größen | automatische Auswahl einer „besten“ Icongröße; der Host wählt |

## Nicht belegte Verträge und Testlücken

Der [Prüfskript](../reference/index.md#prüfskript)-Lauf auf 0.2.1 meldet 28/28 dokumentierte
Exporte mit namentlichem Testbeleg und 52/52 öffentliche Mitglieder mit Testbeleg. Die früheren
`test_gap`-Einträge wurden durch echte semantische Tests ersetzt
(`tests/test_public_contracts.py`), nicht durch bloße Textänderungen. Weiterhin **nicht** durch
einen automatisierten Test zugesagt sind:

- Thread-Sicherheit der Instanzen (aus dem Code abgeleitet, nicht getestet).
- Das Verhalten eines echten Windows-Desktops (Taskleiste, Alt-Tab, Tray-Menü) und ein
  PyInstaller-Frozen-Build; beides bleibt ein manueller Test.
- Die Cachegrenzen des Grafiksets (64 Masken) und des Renderers (96 Ebenen) sind aus dem Code
  abgeleitet; nur der Icon-Cache ist direkt getestet.
- Ein Lauf mit nativem Windows-Qt (`DIE_TEST_NATIVE=1`) ist möglich, aber nicht der
  Standardlauf; die Suite nutzt `QT_QPA_PLATFORM=offscreen`.
- Der PyInstaller-Smoke (`tools/frozen_smoke/frozen_smoke.py`) ist ein manueller Build-Test und
  nicht Teil von `pytest`.

## Entscheidungen des Auftraggebers

| Thema | Stand 0.2.1 | Begründung |
|---|---|---|
| Lizenz | MIT (`LICENSE`, PEP 639 `license = "MIT"`), Copyright (c) 2026 marcosudau-vps | Erklärung des Auftraggebers vom 04.12.2026 |
| Grafikrechte | Eigene, selbst gestaltete Originalgrafik; 15 abgeleitete Masken; keine fremden Lizenzpflichten | Erklärung des Auftraggebers, AP01-Provenienznachweis (16/16 bitgenau) |
| Originale | Bleiben privat, nicht im Paket; Manifest nennt nur neutrale Provenienzangaben und SHA-256 | Keine Veröffentlichung der Originale nötig |
| Version | 0.2.1 (Fehlerkorrekturen gegenüber 0.2.0, kompatible API) | Gezielte Korrekturen ohne API-Bruch |
| Veröffentlichung | Lokal qualifizierter Kandidat, **nicht** veröffentlicht | Kein Upload/Tag/Push ohne ausdrückliche Freigabe |

## Pflege

Neue Befunde gehören mit Pfad, Auswirkung, Reproduktion und Vorschlag in die Befundliste des
Projekts und – wenn sie öffentliche Verträge betreffen – in dieses Kapitel. Behobene Punkte
werden nicht stillschweigend entfernt, sondern mit Version und Testbeleg als behoben markiert.
