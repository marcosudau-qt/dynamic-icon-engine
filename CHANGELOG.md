# Änderungsprotokoll

Alle nennenswerten Änderungen an `dynamic-icon-engine` werden hier festgehalten.
Format angelehnt an [Keep a Changelog](https://keepachangelog.com/de/1.1.0/);
Versionsnummern folgen [Semantic Versioning](https://semver.org/lang/de/).

Bisher ist keine Version veröffentlicht. Alle Einträge beschreiben lokale Stände.

## [1.0.0] – 04.12.2026, lokaler Kandidat, nicht veröffentlicht

- Release: GitHub-Ziel `marcosudau-qt/dynamic-icon-engine`. Der manuelle Workflow qualifiziert den festgelegten Default-Branch-Commit samt Wheel und sdist vor der Tag-Erzeugung. Dry Run ohne Tag/Upload; Freigabe an Version und Commit gebunden.

### Behoben
- **DIE-RV01:** `render_image` konnte bei einer für den Sicherheitsabstand zu kleinen Größe
  (1/2 px) nach der fangbaren `GraphicSetError` mit einem Qt-Fatal (`0xC0000409`) abbrechen,
  weil der `QPainter` noch aktiv war. Die Vordergrundmaske wird jetzt vor dem Painter
  aufgelöst; alle Paint-Device-Freigaben nutzen `try/finally`. Regressionstests laufen in
  getrennten Prozessen. Gültige Bilder bleiben pixelgleich.
- **DIE-RV02/A2:** Ein identisches `set_appearance` nach `unregister` der Animation ist jetzt
  ein No-op (`False`); die laufende Animation behält ihren Snapshot.
- **DIE-RV02/A3:** Unicode-Ziffern als Manifest-Größe ergeben `GraphicSetError` statt
  `ValueError`.
- **DIE-RV02/A5–A7:** Falsche Bildtypen im `GraphicSet` ergeben `GraphicSetError`;
  `unhashable in AnimationRegistry` liefert `False`; `max_cached_icons=True` wird abgelehnt.
- **DIE-RV02/A4:** Der `errors.py`-Docstring beschreibt die tatsächliche Fehlerhierarchie.

### Geändert
- **Lizenz:** MIT (`LICENSE`, PEP 639 `license = "MIT"`, `license-files = ["LICENSE"]`),
  Copyright (c) 2026 marcosudau-vps; Sperrclassifier `Private :: Do Not Upload` entfernt.
- **Provenienz:** Das ausgelieferte Manifest nennt keine internen Quell-/Hostpfade mehr,
  sondern neutrale Angaben zu den privaten Originalen; Maskenpixel und Dateihashes bleiben
  unverändert.
- **Dokumentation:** Anwender-, Entwickler- und Referenzdoku auf 1.0.0 und MIT aktualisiert;
  die 13 früheren `test_gap`-Einträge sind durch semantische Tests belegt.
- **Paketierung:** `MANIFEST.in` liefert Doku, Beispiele, Tests sowie benötigte `scripts/` und
  `tools/` im sdist; private Originale/Arbeitsakten bleiben ausgeschlossen.
- **Release:** `.github/workflows/release.yml` startet ausschlie?lich manuell
  vom Default-Branch mit expliziter Version, Commit und Best?tigung; `dry_run=true`
  ist Standard. Die vollst?ndige CI qualifiziert den Commit vor der Tag-Erzeugung.
  Schreibjobs pr?fen Freigabe und qualifizierte Artefakt-ID/Manifest erneut; kein
  erneuter Build. Die Umgebung `pypi` sch?tzt Tag-Erzeugung und Upload.
  Der CI-Build beh?lt den festen `SOURCE_DATE_EPOCH=1796342400`.
- **Lizenz-Gates:** Guard und `check_dist` verlangen exakt `license = "MIT"`,
  `license-files = ["LICENSE"]`, den vollständigen MIT-Text mit
  `Copyright (c) 2026 marcosudau-vps` sowie die bytegleiche `LICENSE` in Wheel und sdist.
- **Tests/CI:** 238 Tests gesamt (203 integrierte Bestandstests + 35 Regressionen);
  sdist- und installierte-Wheel-Tests, Referenzchecker `--strict` und Workflow-Policy in CI.

## [0.2.0] – lokaler Stand, nicht veröffentlicht

### Hinzugefügt
- `CircleProfile`: alternatives Renderprofil mit farbigem Kreis auf transparenter
  Außenfläche, optionaler Kontur und animierter Deckkraft nur für die Füllung. Das Profil
  lädt kein Grafikset; `symbol_ext=True` ist damit ungültig.

## [0.1.x] – interne Vorstufen, nicht veröffentlicht

### Hinzugefügt
- Erste eigenständige Fassung: `IconAppearance`, `AnimationDefinition`/`AnimationRegistry`
  mit den generischen Presets `pulse_slow`, `blink_fast` und `blink_triple`,
  austauschbares `GraphicSet` mit mitgeliefertem Standardgrafikset, `IconRenderer`
  (`QIcon` in 16–256 px) und `IconController` mit den Signalen `iconChanged` und
  `animationFinished`; Testlabor `dynamic-icon-testlab`.

### Behoben
- `IconController`: Ein Slot, der synchron auf `iconChanged` reagiert (z. B. mit
  `dispose()`, `stop_animation()`, `replay()` oder einem neuen Aussehen), kann keinen
  veralteten Lauf mehr fortsetzen oder ein überholtes `animationFinished` auslösen.
- Mutierende Controller-Methoden einschließlich `dispose()` setzen den GUI-Thread voraus
  und weisen andere Threads verständlich ab.
