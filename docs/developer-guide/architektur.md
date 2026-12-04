# Architektur und Zuständigkeiten

Zurück zum [Leitfaden](index.md) · API-Details: [Referenz](../reference/index.md)

## Komponenten

Die Engine besteht aus fünf fachlichen Modulen plus Fehlerklassen. Die Abhängigkeiten laufen nur
in eine Richtung; nichts im Kern kennt das Testlabor.

```mermaid
flowchart LR
    host([Host-Anwendung]) -- "IconAppearance" --> controller
    subgraph kern[Kern: dynamic_icon_engine]
        appearance[appearance<br/>IconAppearance, Farbprüfung]
        animation[animation<br/>Definition, Registry, Kurven]
        graphic_set[graphic_set<br/>Alpha-Masken, Manifest]
        renderer[renderer<br/>IconRenderer, CircleProfile]
        controller[controller<br/>IconController, QTimer]
        errors[errors]
    end
    controller --> renderer
    controller --> animation
    renderer --> graphic_set
    renderer --> appearance
    animation --> appearance
    controller -- "iconChanged(QIcon)" --> host
    testlab[[testlab – Demo]] -.-> controller
    resources[(resources/default)] -.-> graphic_set
```

| Komponente | Zuständig für | Nicht zuständig für | Qt-Bedarf |
|---|---|---|---|
| `appearance` | Vertrag `IconAppearance`, Farbformat `#RRGGBB` | Bedeutung von Farben | keiner |
| `animation` | Animationsdefinition, Validierung, Kurve als reine Funktion der Zeit, Registry | Timer, Rendering | keiner |
| `graphic_set` | Laden/Prüfen von Alpha-Masken, Platzierung je Größe, Maskencache | Farben, Hintergrund | `QtGui` (`QImage`, `QPainter`), keine Anwendung |
| `renderer` | Bild/Icon aus Erscheinungsbild + Deckkraft, Icon- und Ebenencache | Zeit, Zustand | `QtGui`; `render_icon` braucht `QGuiApplication` |
| `controller` | aktueller Zustand, Animationsablauf, Timer, Signale, Lebenszyklus | Fenster, Tray-Icon, `QApplication` | `QtCore`/`QtGui`, GUI-Thread |
| `errors` | Fehlerhierarchie | – | keiner |
| `resources/default` | neutrales Standardgrafikset (Daten) | – | – |
| `testlab` | visuelle Prüfung, Host-Referenzdaten | Kernverhalten | `QtWidgets` |

Quellen: [`src/dynamic_icon_engine/`](../../src/dynamic_icon_engine/__init__.py); die
Importregeln prüft `test_core_imports_only_stdlib_pyside6_and_itself`
([`tests/test_neutrality.py`](../../tests/test_neutrality.py)).

## Aufgabenteilung Host ↔ Engine

| Host | Engine |
|---|---|
| besitzt `QApplication`, Fenster, `QSystemTrayIcon` | erzeugt oder beendet nichts davon |
| entscheidet, *welches* Erscheinungsbild wann gilt (fachliche Projektion) | kennt keine Fachzustände |
| verbindet `iconChanged` mit z. B. `QSystemTrayIcon.setIcon`/`setWindowIcon` | sendet Icons synchron bei sichtbarer Änderung |
| registriert eigene Animationen oder nutzt die generischen Presets | validiert und spielt sie ab |
| ruft `dispose()` vor dem Verwerfen (oder setzt `parent`) | stoppt danach Timer und Signale endgültig |

Wie Windows Fenstericons in Taskleiste/Alt-Tab übernimmt und skaliert, liegt beim
Betriebssystem; dafür gibt die Engine keine Zusage.

## Bewusste Nicht-Ziele (Stand 0.2.1)

- keine fachliche Abbildung Zustand → Farbe/Animation;
- keine Formeditoren; Formen kommen aus Grafiksets oder dem festen `CircleProfile`;
- keine GPU, kein Pillow; Rendering nur mit `QImage`/`QPainter`;
- keine Aussage zur Farbfehlsichtigkeit (das Testlabor misst nur Luminanzkontraste).

## Neutralität

Kernmodule (`src/dynamic_icon_engine/*.py`) dürfen keine Host-Fachbegriffe enthalten;
`test_core_has_no_domain_terms` sucht dafür ein festes Wortmuster. Die Prüfung erfasst **nur**
die Python-Dateien der obersten Paketebene, nicht `resources/default/manifest.json`, nicht
`testlab/` und nicht `tools/`. Dort stehen Host-Begriffe (siehe
[Grafikset und Provenienz](grafikset-provenienz.md) und [Offene Verträge](offene-vertraege.md)).
