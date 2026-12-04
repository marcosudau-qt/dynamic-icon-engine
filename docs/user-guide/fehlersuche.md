# Fehlersuche und Grenzen

## Fehlerarten

Alle gezielt ausgelösten Fehler der Engine erben von `DynamicIconEngineError`. Fehler bei
Eingaben sind zusätzlich `ValueError`. Die Meldungstexte sind deutsch und nennen den
fehlerhaften Wert.

| Fehler | Typischer Anlass | Abhilfe |
|---|---|---|
| `InvalidAppearanceError` | Farbe nicht `#RRGGBB`; `symbol_ext` kein `bool`; Animationsname nicht registriert; `symbol_ext=True` ohne Erweiterungsebene bzw. mit Kreisprofil | Eingabe korrigieren. Der Controller behält den letzten gültigen Zustand. |
| `InvalidAnimationError` | Regel einer `AnimationDefinition` verletzt; Name ungültig, reserviert (`"none"`) oder schon registriert; `replay()` nach Entfernen der Definition | Werte anpassen; zum Ersetzen `register(..., replace=True)` |
| `GraphicSetError` | Datei fehlt, defektes PNG, kein Alphakanal, leere Maske, unterschiedliche Maskengrößen, ungültiges Manifest oder Dateiname | Grafikset prüfen; Meldung nennt Ebene und Datei |
| `RuntimeError` | `IconController`/`render_icon()` ohne bestehende `QGuiApplication` oder außerhalb des GUI-Threads | Anwendung zuerst erzeugen; Aufrufe in den GUI-Thread verlagern |
| `ValueError` (sonstige) | Renderer mit Grafikset **und** Kreisprofil; widersprüchliche `graphic_set`/`renderer` im Controller; `frame_interval_ms` < 10; ungültige `sizes`, `border_width` oder `background_opacity` | Argumente korrigieren |

Alle Engine-Fehler gemeinsam abfangen:

```python
from dynamic_icon_engine import DynamicIconEngineError

try:
    controller.set_appearance(appearance_from_settings)
except DynamicIconEngineError as exc:
    log.warning("Icon-Einstellung ungültig: %s", exc)
```

## Häufige Probleme

**Das Tray-Icon erscheint nicht.**
- Wurde `tray.show()` aufgerufen und liefert `QSystemTrayIcon.isSystemTrayAvailable()` `True`?
- Wurde `iconChanged` **vor** dem ersten `set_appearance` verbunden? Sonst
  `tray.setIcon(controller.icon())` nachholen. Qt warnt mit „No Icon set“, wenn ein Tray-Icon
  ohne Icon angezeigt wird.
- In einer Umgebung ohne Desktop (z. B. `QT_QPA_PLATFORM=offscreen` auf einem Build-Server)
  gibt es kein Tray.

**Die Animation läuft nicht.**
- Ist `animation` gesetzt (nicht `"none"`)? `controller.is_animating` zeigt den Zustand.
- Wurde dasselbe Aussehen erneut gesetzt? Das startet bewusst nichts neu – auch keine bereits
  beendete endliche Animation. Dafür gibt es `replay()`.
- Läuft die Qt-Ereignisschleife (`app.exec()`)? Der Animationstimer braucht sie. Lange
  Berechnungen im GUI-Thread lassen Bilder ausfallen; die Animation springt danach an die
  zeitlich richtige Stelle.

**Nach dem Beenden kommen noch Signale oder Timer-Warnungen.**
`controller.dispose()` vor dem Verwerfen bzw. in `aboutToQuit` aufrufen.

**Das Icon wirkt auf HiDPI-Bildschirmen zu groß oder unscharf, wenn ich es selbst auslese.**
`icon.pixmap(QSize(16, 16))` liefert dort eine größere Pixmap. Für exakte Pixel
`icon.pixmap(QSize(16, 16), 1.0)` verwenden (siehe [Integration](integration.md#hidpi-und-pixelgrößen)).

**Das Fenstericon in Taskleiste oder Alt-Tab ändert sich nicht oder verzögert.**
Das entscheidet das Betriebssystem; die Engine gibt dafür keine Zusage. Für sich ändernde
Icons das Tray-Icon verwenden.

**In der eingefrorenen Anwendung: `GraphicSetError: Grafikset-Manifest: Datei nicht gefunden`.**
Die Ressourcendateien wurden nicht mitgenommen. Siehe
[Integration – PyInstaller](integration.md#eingefrorene-anwendungen-pyinstaller).

**Im Kreisprofil ist kein Symbol zu sehen.**
Das ist so vorgesehen: `CircleProfile` zeichnet nur Kreis und optionale Kontur.

**`"#103c85"` und `"#103C85"` gelten als gleich.**
Farben werden großgeschrieben normalisiert; beide ergeben dasselbe Aussehen, ein erneutes
Setzen gibt `False` zurück.

**Ein Skript ohne Fenster soll Icons erzeugen.**
`render_icon()` und `IconController` brauchen eine `QGuiApplication`. Für Dateien genügt
`IconRenderer().render_image(...)` ohne Anwendung, siehe
[examples/headless_render.py](../../examples/headless_render.py).

## Grenzen

- **Keine fachliche Logik.** Welche Farbe oder Animation zu welchem Zustand gehört, legt die
  Anwendung fest.
- **Formen:** vollflächiges Quadrat mit Grafikset oder Kreis (`CircleProfile`). Kein
  Formeditor, keine abgerundeten Ecken; im Kreisprofil kein Symbol. Zusätzliche Elemente wie
  eine Kontur um das Symbol lassen sich nur als Teil eines Grafiksets abbilden.
- **Animation:** ausschließlich die Hintergrunddeckkraft, Übergänge `smooth` oder `step`.
  Außer `period_ms > 0` gibt es keine Mindestperiode; schnelle Blinkfolgen (mehr als 3 Wechsel/s)
  sollten vermieden werden.
- **Threads:** alle Qt-bezogenen Aufrufe nur im GUI-Thread.
- **Fenstericons:** Darstellung und Aktualisierung in Taskleiste und Alt-Tab liegen beim
  Betriebssystem.
- **Farben:** keine Prüfung auf ausreichenden Kontrast; die Kontrastangaben des Testlabors sind
  reine Luminanzkontraste. Eine Eignung für Farbfehlsichtige wird nicht zugesagt.
- **Plattformen:** entwickelt und geprüft unter Windows; andere Plattformen sind nicht
  gesondert geprüft.
- **Veröffentlichung:** Version 1.0.0 ist ein lokaler Kandidat und noch nicht veröffentlicht.

Zurück zum [Benutzerhandbuch](index.md).
