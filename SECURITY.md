# Sicherheitsrichtlinie

## Unterstützte Versionen

Bisher ist keine Version veröffentlicht. Nach der ersten Veröffentlichung erhält nur die
jeweils neueste veröffentlichte Version Sicherheitskorrekturen.

## Schwachstellen melden

Bitte Sicherheitslücken **nicht** als öffentliches Issue, Pull Request oder Diskussion melden.

> **Offen:** Ein vertraulicher Meldeweg (z. B. private Sicherheitsmeldung der künftigen
> Repository-Plattform oder eine dafür bestimmte Adresse) wird vor der Veröffentlichung vom
> Maintainer festgelegt und hier eingetragen.

Hilfreich in einer Meldung sind: betroffene Version, Python- und PySide6-Version,
Betriebssystem, eine minimale Reproduktion und die beobachtete Auswirkung.

## Sicherheitsrelevanter Umfang

Die Engine ist eine reine Rendering-Bibliothek für den lokalen GUI-Prozess:

- keine Netzwerkzugriffe, keine Unterprozesse; der Kern schreibt keine Dateien (nur das
  Testlabor speichert auf ausdrücklichen Aufruf mit `--smoke --screenshot DIR` Screenshots);
- liest nur das mitgelieferte Grafikset über `importlib.resources` oder ein vom Host
  ausdrücklich übergebenes Grafikset (`GraphicSet.load(...)`: `manifest.json` als JSON und
  PNG-Dateien, die Qt dekodiert);
- führt keinen Code aus Grafiksets oder Manifesten aus.

Relevant sind daher vor allem Fehler beim Laden präparierter Grafiksets (Manifest oder PNG),
etwa Abstürze oder übermäßiger Speicher- bzw. Rechenaufwand. Grafiksets aus nicht
vertrauenswürdigen Quellen sollten Hosts nicht ungeprüft laden. Schwachstellen in Qt/PySide6
selbst bitte direkt an das jeweilige Projekt melden.
