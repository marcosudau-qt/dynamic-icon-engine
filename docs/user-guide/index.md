# Benutzerhandbuch – Dynamic Icon Engine

Dieses Handbuch richtet sich an Python-Entwicklerinnen und -Entwickler, die in einer
PySide6-Anwendung ein Tray-Icon, ein Fenstericon oder ein anderes `QIcon` dynamisch darstellen
wollen. Grundkenntnisse in Python und Qt (Anwendung, Signale/Slots, Ereignisschleife) werden
vorausgesetzt.

> Version 1.0.0 ist ein lokaler Veröffentlichungskandidat und noch nicht veröffentlicht.

## Die Grundidee in einem Satz

Die Anwendung sagt, **wie** das Icon aussehen soll – die Engine sorgt dafür, dass es so
aussieht:

```text
Anwendung ──IconAppearance──▶ IconController ──iconChanged(QIcon)──▶ Tray / Fenster / Widget
                                  │
                                  └── IconRenderer (Grafikset oder CircleProfile)
```

Die Engine kennt keine fachlichen Zustände wie „verbunden“ oder „Fehler“. Diese Zuordnung
bleibt vollständig in der Anwendung.

## Inhalt

| Kapitel | Inhalt |
|---|---|
| [Installation](installation.md) | Voraussetzungen, lokale Installation, Prüfung |
| [Erste Schritte](erste-schritte.md) | Schnellstart Schritt für Schritt, GUI-Thread, Lebenszyklus |
| [Aussehen festlegen](darstellung.md) | `IconAppearance`, Farben, Quadrat und Kreisprofil, Symbol-Erweiterung |
| [Animationen](animationen.md) | Presets, eigene Definitionen, endliche Animationen, Wechsel |
| [Grafiksets](grafiksets.md) | Standard-Grafikset, eigene Masken, Manifest, Freistellmaske |
| [Integration](integration.md) | Tray, Fenstericon, HiDPI, Threads, Beenden, PyInstaller |
| [Typische Szenarien](szenarien.md) | Rezepte für häufige Aufgaben |
| [Testlabor](testlabor.md) | Farben und Animationen interaktiv ausprobieren |
| [Fehlersuche und Grenzen](fehlersuche.md) | Fehlermeldungen, häufige Probleme, Grenzen |

## Weitere Dokumentation

- [API-Referenz](../reference/index.md) – vollständige Signaturen, Parameter, Rückgabewerte
  und Fehler aller öffentlichen Klassen und Funktionen. Dieses Handbuch erklärt die Nutzung
  und verweist für Details dorthin.
- [Entwicklerhandbuch](../developer-guide/index.md) – für die Arbeit am Projekt selbst.
- [Beispiele](../../examples/) – kleine, vollständige und ausführbare Programme.
- [Projektübersicht (README)](../../README.md)
