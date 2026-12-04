# Integration in eine Anwendung

## Rollenverteilung

| Gehört der Anwendung | Gehört der Engine |
|---|---|
| `QApplication`, Fenster, `QSystemTrayIcon`, Menüs | Rendern der Icons, Animationstimer |
| Entscheidung, welches Aussehen wann gilt | Prüfung der Eingaben, Signal `iconChanged` |
| Beenden der Anwendung | Aufräumen in `dispose()` |

Die Engine zeigt nichts selbst an. Sie erzeugt keine Fenster, kein Tray-Icon und keine
Anwendung.

## Tray-Icon

```python
tray = QSystemTrayIcon(window)
tray.setToolTip("Meine Anwendung")
controller.iconChanged.connect(tray.setIcon)
controller.set_appearance(IconAppearance("#103C85", "#FFFFFF"))
if QSystemTrayIcon.isSystemTrayAvailable():
    tray.show()
```

Das Tray-Icon ist der Hauptanwendungsfall für Animationen: Jeder Animationsschritt erzeugt ein
`iconChanged`, und `tray.setIcon` übernimmt ihn. Prüfen Sie mit
`QSystemTrayIcon.isSystemTrayAvailable()`, ob ein Tray vorhanden ist, und sehen Sie eine
Alternative vor (z. B. nur das Fenstericon). Vollständiges Beispiel mit Wechseln und sauberem
Beenden: [examples/tray_example.py](../../examples/tray_example.py).

## Fenstericon und andere Widgets

```python
controller.iconChanged.connect(window.setWindowIcon)
controller.iconChanged.connect(lambda icon: button.setIcon(icon))
```

`setWindowIcon` funktioniert; wie Windows Taskleiste und Alt-Tab-Ansicht Fenstericons
aktualisieren und skalieren, liegt jedoch beim Betriebssystem. Dafür gibt die Engine keine
Zusage – für sich ständig ändernde Icons ist das Tray-Icon der verlässlichere Ort. Für
statische Icons genügt `IconRenderer().render_icon(...)` ohne Controller.

Ohne Qt Widgets (z. B. in einer QML-Anwendung mit `QGuiApplication`) funktionieren
`IconController` und `render_icon` ebenfalls; das Icon kann dann z. B. an
`QWindow.setIcon` übergeben werden. `QSystemTrayIcon` selbst gehört zu Qt Widgets und
benötigt eine `QApplication`.

## Mehrere Icons

Jeder Controller verwaltet genau ein Icon und genau einen Timer. Für zwei unabhängig
animierte Icons erzeugen Sie zwei Controller. Ein Controller kann dagegen beliebig viele
Empfänger versorgen (Tray **und** Fenster).

## HiDPI und Pixelgrößen

Jedes `QIcon` enthält Pixmaps in 16, 20, 24, 32, 48, 64, 128 und 256 px. Bei 125 %, 150 %
oder 200 % Bildschirmskalierung wählt Qt für 16 logische Pixel direkt die passende
20-, 24- bzw. 32-px-Pixmap – es wird nichts nachträglich verwischt.

Wichtig beim eigenen Auslesen: `icon.pixmap(QSize(16, 16))` liefert auf einem HiDPI-Bildschirm
eine **größere** Pixmap. Für exakt 16 × 16 Gerätepixel geben Sie das Pixelverhältnis an:

```python
pixmap = icon.pixmap(QSize(16, 16), 1.0)
```

## Threads

- Erzeugen und benutzen Sie `IconController` und `IconRenderer.render_icon()` nur im
  **GUI-Thread**. Der Controller prüft das bei jedem Aufruf (auch bei `dispose()`) und löst
  sonst `RuntimeError` aus.
- Kommen Zustandsänderungen aus einem Arbeits-Thread, leiten Sie sie per Qt-Signal (queued
  connection) in den GUI-Thread und rufen dort `set_appearance` auf.
- `IconRenderer.render_image()` benötigt keine Qt-Anwendung. Verwenden Sie dafür pro Thread
  einen eigenen Renderer.

## Lebenszyklus und Beenden

- `dispose()` vor dem Verwerfen eines Controllers aufrufen – spätestens in
  `QApplication.aboutToQuit`. Danach laufen kein Timer und keine Signale mehr.
- Wird während eines `iconChanged`-Slots das Aussehen gewechselt, gestoppt, neu gestartet oder
  `dispose()` aufgerufen, verfallen alle noch ausstehenden Schritte des alten Ablaufs; es kommt
  kein verspätetes Bild.
- Ein `parent` (z. B. das Hauptfenster) sorgt dafür, dass Qt den Controller zusammen mit dem
  Elternobjekt löscht. Das ersetzt nicht den bewussten `dispose()`-Aufruf, wenn das Icon vorher
  verschwinden soll.

```python
def shutdown() -> None:
    controller.dispose()
    tray.hide()

app.aboutToQuit.connect(shutdown)
```

## Eingefrorene Anwendungen (PyInstaller)

Die Engine liest ihr Standard-Grafikset über `importlib.resources`. Beim Einfrieren müssen
diese Datendateien mitgenommen werden:

```powershell
pyinstaller --onedir --collect-data dynamic_icon_engine meine_anwendung.py
```

In einer `.spec`-Datei entspricht das
`datas=collect_data_files("dynamic_icon_engine")` (aus `PyInstaller.utils.hooks`). Benötigt
werden `dynamic_icon_engine/resources/default/*.png` und `manifest.json` (16 Dateien, ca. 30 kB).

Das Paket muss dafür in der Build-Umgebung **installiert** sein (z. B. als Wheel). Wird es nur
über einen Suchpfad wie `--paths src` gefunden, findet `collect_data_files` die Ressourcen
nicht. Zur Laufzeit meldet die Engine das dann als
`GraphicSetError: Grafikset-Manifest: Datei nicht gefunden: …`.

Eigene Grafiksets müssen Sie selbst mitliefern (z. B. mit `--add-data`) und über
`importlib.resources` oder einen Pfad relativ zur Anwendung laden.

Weiter mit [Typische Szenarien](szenarien.md).
