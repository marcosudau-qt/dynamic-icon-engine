# Testlabor

Das Testlabor ist ein eigenständiges Fenster, um Farben, Erweiterungsebene und Animationen
auszuprobieren, bevor sie in eine Anwendung übernommen werden. Es benutzt ausschließlich die
öffentliche API und das Standard-Grafikset. Es ist Demo- und Prüfwerkzeug, **nicht** Teil des
Engine-Kerns; der Kern importiert es nicht.

## Starten

```powershell
.venv\Scripts\dynamic-icon-testlab.exe
.venv\Scripts\python.exe -m dynamic_icon_engine.testlab                       # gleichwertig
.venv\Scripts\python.exe -m dynamic_icon_engine.testlab --color-scheme dark   # dunkles Farbschema
```

`--color-scheme` akzeptiert `system` (Standard, folgt dem Betriebssystem), `light` und `dark`.

Im Quellverzeichnis ohne Installation gibt es zusätzlich `start_testlab.bat`. Es erwartet eine
lokale `.venv` mit PySide6 und setzt den Suchpfad auf `src`.

## Registerkarte „Vorschau“

- **Darstellung (IconAppearance):** Hintergrund- und Symbolfarbe als `#RRGGBB` eingeben oder
  über „Wählen …“ aussuchen, `symbol_ext` umschalten, Animation auswählen. Ungültige Eingaben
  werden mit der Meldung der Engine angezeigt; der letzte gültige Zustand bleibt.
- **Testfall laden:** vordefinierte Beispielkombinationen als Ausgangspunkt. Ihre Namen sind
  Referenzdaten des Testlabors und haben für die Engine keine Bedeutung.
- **Animationsparameter:** eine eigene Definition (`custom`) mit `min_opacity`, `max_opacity`,
  `period_ms`, `hold_max_ms`, `transition` und `repetitions` registrieren und sofort anwenden.
  Die Periode ist hier auf mindestens 200 ms begrenzt. „Replay“ und „Animation stoppen“ rufen
  `replay()` bzw. `stop_animation()` auf.
- **Vorschau:** das aktuelle Icon in Originalgröße (16, 20, 24, 32, 64 px) auf hellem und
  dunklem Untergrund sowie 16/20/24 px stark vergrößert (pixelgenau).
- **Optional:** Fenstericon dem Icon folgen lassen (`setWindowIcon`) und einen temporären
  Tray-Test starten. Das Tray-Icon erscheint nur auf ausdrücklichen Klick und wird mit einem
  zweiten Klick wieder entfernt.

## Registerkarte „Vergleich Farbkombinationen“

Alle vordefinierten Kombinationen untereinander: Farben, Luminanzkontrast (WCAG-Formel)
zwischen Hintergrund- und Symbolfarbe, Animation, Originalgrößen auf hellem und dunklem
Untergrund, bei animierten Fällen zusätzlich das Bild im tiefsten Punkt der Animation, sowie
eine dreifache Vergrößerung. Der Kontrastwert misst nur Helligkeitsunterschiede, nicht
Farbtonunterschiede.

## Automatischer Kurzlauf

```powershell
.venv\Scripts\python.exe -m dynamic_icon_engine.testlab --smoke
.venv\Scripts\python.exe -m dynamic_icon_engine.testlab --smoke --duration-ms 100 --screenshot ausgabe
```

`--smoke` lädt alle Testfälle nacheinander, wendet eine eigene Animation an, schließt das
Fenster und beendet sich mit Exitcode 0, wenn alles übernommen wurde. `--screenshot VERZEICHNIS`
speichert dabei einige Fensteraufnahmen; `--duration-ms` ist die Verweildauer je Schritt
(Standard 250 ms).

Zurück zum [Benutzerhandbuch](index.md).
