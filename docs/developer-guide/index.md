# Entwicklerleitfaden – Dynamic Icon Engine

*English summary: Developer guide (German) for maintainers of `dynamic_icon_engine`: components,
data flow and lifecycle, error and threading model, extension points, invariants, graphic-set
provenance and the demo test lab. The API details live in the [reference](../reference/index.md).*

Dieser Leitfaden richtet sich an Personen, die die Engine **warten, erweitern oder prüfen**.
Wer die Engine nur in eine Anwendung einbindet, beginnt mit dem
[Anwenderhandbuch](../user-guide/index.md) bzw. dem [README](../../README.md); jede einzelne
Klasse, Methode und jedes Format steht in der [Referenz](../reference/index.md).

Stand: Quellbasis 1.0.0, lokal qualifizierter Kandidat, **nicht** veröffentlicht.
Lizenz: MIT (siehe [Lizenz und Provenienz](grafikset-provenienz.md#herkunft-und-rechte));
die tatsächliche Veröffentlichung bleibt ein separater manueller Schritt.

## Kapitel

1. [Architektur und Zuständigkeiten](architektur.md) – Komponenten, Abhängigkeiten, was die
   Engine bewusst nicht tut.
2. [Datenfluss und Lebenszyklus](datenfluss-lebenszyklus.md) – vom `IconAppearance` zum
   `iconChanged`-Signal, Timersteuerung, monotone Zeit, Zustände des Controllers.
3. [Fehler- und Threadingmodell](fehler-threading.md) – Fehlerarten, GUI-Thread-Regeln,
   Reentrancy aus synchronen Slots.
4. [Erweiterungspunkte und Invarianten](erweiterung-invarianten.md) – was ohne Codeänderung
   austauschbar ist und welche Eigenschaften jede Änderung erhalten muss (mit Testbeleg).
5. [Grafikset und Provenienz](grafikset-provenienz.md) – Maskenmodell, mitgeliefertes Set,
   Ableitungswerkzeug, offene Rechtefrage.
6. [Testlabor, Tests und Werkzeuge](testlab-werkzeuge.md) – Abgrenzung der Demo, Testsuite,
   Entwicklerwerkzeuge, Referenzprüfung.
7. [Offene Verträge und Befunde](offene-vertraege.md) – nicht belegte Zusagen und nachgewiesene
   Abweichungen zwischen Doku/Docstrings und Verhalten.

## Kurzfassung

- Der Host liefert nur ein **Erscheinungsbild** (`IconAppearance`: Hintergrundfarbe,
  Symbolfarbe, optionale Zusatzebene, Animationsname). Die Engine rendert daraus `QIcon`s und
  liefert sie per Qt-Signal aus.
- Einzige Animation: die **Deckkraft des Hintergrunds**, berechnet aus monotoner Zeit.
- Kernmodule importieren nur Standardbibliothek und `PySide6.QtCore`/`QtGui`, kein `QtWidgets`,
  und enthalten keine Fachbegriffe eines Hosts (per Test geprüft).
- `IconController` und `render_icon` nur im GUI-Thread einer bestehenden `QGuiApplication`;
  `render_image` funktioniert auch ohne Anwendung.
- Das Testlabor (`dynamic_icon_engine.testlab`) ist eine Demo im selben Paket, kein Teil des Kerns.
