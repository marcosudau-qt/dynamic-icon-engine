"""External test data for the test lab and visual evidence - NOT part of the engine core.

The colour candidates and the case table are host reference data used only for
visual checks. Names describe a later host's situation; the engine itself never
sees or interprets them.
"""

from __future__ import annotations

from dataclasses import dataclass

from dynamic_icon_engine import IconAppearance

#: Candidate colours (not finalized).
CANDIDATES: dict[str, str] = {
    "dunkelblau": "#103C85",
    "hellblau": "#36B9F5",
    "dunkelgrün": "#087A38",
    "hellgrün": "#58EE75",
    "weiß": "#FFFFFF",
    "gelb": "#FFDD32",
    "rot": "#CE2028",
    "hellgrau": "#C7CCD2",
    "dunkel": "#202020",
}

#: Typical tray/taskbar surroundings used for previews.
SURROUNDINGS: dict[str, str] = {"hell": "#F3F3F3", "dunkel": "#202020"}


@dataclass(frozen=True)
class TestCase:
    __test__ = False  # not a pytest class

    name: str
    background: str
    symbol: str
    symbol_ext: bool
    animation: str

    def appearance(self) -> IconAppearance:
        return IconAppearance(CANDIDATES[self.background], CANDIDATES[self.symbol], self.symbol_ext, self.animation)


#: Host reference table (visual checks only).
TEST_CASES: tuple[TestCase, ...] = (
    TestCase("Blau Ruhe", "dunkelblau", "weiß", False, "none"),
    TestCase("Blau Warten", "hellblau", "dunkelgrün", False, "none"),
    TestCase("Blau Aufnahme", "hellblau", "hellgrün", False, "none"),
    TestCase("Blau Nachlauf", "dunkelblau", "dunkelgrün", False, "blink_fast"),
    TestCase("Grün Ruhe", "dunkelgrün", "weiß", False, "none"),
    TestCase("Grün Warten", "hellgrün", "dunkelblau", False, "none"),
    TestCase("Grün Aufnahme", "hellgrün", "hellblau", False, "none"),
    TestCase("Grün Nachlauf", "dunkelgrün", "dunkelblau", False, "blink_fast"),
    TestCase("Wiederverbindung", "gelb", "dunkel", False, "pulse_slow"),
    TestCase("Wieder betriebsbereit (blau)", "dunkelblau", "weiß", False, "blink_triple"),
    TestCase("Wieder betriebsbereit (grün)", "dunkelgrün", "weiß", False, "blink_triple"),
    TestCase("Fatal", "rot", "weiß", False, "none"),
    TestCase("Deaktiviert", "hellgrau", "rot", True, "none"),
)


def relative_luminance(color: str) -> float:
    """WCAG 2.x relative luminance of ``#RRGGBB``."""
    def channel(value: int) -> float:
        c = value / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(a: str, b: str) -> float:
    """WCAG contrast ratio (1 .. 21). A luminance measure only - says nothing about hue."""
    la, lb = sorted((relative_luminance(a), relative_luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


#: Colour optimisation proposals (meaning unchanged: light stays light, dark stays dark).
PROPOSALS: tuple[tuple[str, str], ...] = (
    ("Blau/Grün Aufnahme (hell auf hell, Kontrast 1,48)",
     "Zwei helle Farben erreichen kaum mehr als ~2:1 Luminanzkontrast; die Unterscheidung trägt fast nur der "
     "Farbton. Vorschlag: hellblau etwas satter #2BA8E6 und hellgrün etwas heller #7CF79A (1,99:1). "
     "Bei 16 px bleibt das Symbol dennoch schwach - Alternative im späteren Host: neutrale dunkle Kontur im "
     "Grafikset (nicht umgesetzt, da nicht zwingend)."),
    ("Blau Nachlauf (dunkelgrün auf dunkelblau, 1,92)",
     "Symbol leicht aufhellen, bleibt dunkelgrün: #12A150 (3,11:1). Während blink_fast sinkt die Hintergrund-"
     "deckkraft auf 40 %; auf dunkler Taskleiste wird das Symbol dann vom Umfeld getragen."),
    ("Grün Nachlauf (dunkelblau auf dunkelgrün, 1,92)",
     "Symbol dunkler: #0A2E6E (2,36:1). Mehr ist ohne Bedeutungswechsel (dunkel/dunkel) kaum erreichbar."),
    ("Deaktiviert (rot auf hellgrau, 3,37)",
     "Rot etwas dunkler #B0141C (4,39:1) verbessert die Balkenlesbarkeit bei 16 px."),
    ("Wiederverbindung / Grün Warten auf heller Taskleiste",
     "gelb (#FFDD32) und hellgrün haben zur hellen Taskleiste nur 1,2-1,4:1; das vollflächige Quadrat hebt "
     "sich dort fast nur über den Farbton ab. Kein Handlungsbedarf, aber beim Host-Test beachten."),
)
