"""Create visual evidence for all reference colour combinations and the animation curves.

Writes into ``arbeitsdateien/01_engine/nachweise/visuell`` (or the directory given):
* ``kombinationen_echte_groesse.png`` - 16/20/24/32/48/64 px 1:1 on light and dark surroundings,
  plus the minimum-opacity frame of animated cases
* ``kombinationen_vergroessert.png`` - 16/20/24 px, 8x nearest neighbour, light and dark
* ``einzelicons/<case>_<size>.png`` - raw rendered icons (1:1)
* ``animationskurven.png`` + ``animationskurven.csv`` - sampled opacity of the generic presets
* ``kontraste.md`` - WCAG luminance contrast table
* ``render_zeiten.txt`` - render time per frame (all 8 sizes)
"""

from __future__ import annotations

import csv
import re
import sys
import time
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPen, QPolygonF

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dynamic_icon_engine import GENERIC_PRESETS, IconRenderer, sample_animation  # noqa: E402
from dynamic_icon_engine.testlab.palette import SURROUNDINGS, TEST_CASES, contrast_ratio  # noqa: E402

REAL_SIZES = (16, 20, 24, 32, 48, 64)
ZOOM_SIZES = (16, 20, 24)
ZOOM = 8


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower().replace("ü", "ue").replace("ö", "oe")).strip("_")


def text(p: QPainter, x: float, y: float, value: str, color: str = "#000000", size: int = 11, bold=False) -> None:
    font = QFont("Segoe UI", size)
    font.setBold(bold)
    p.setFont(font)
    p.setPen(QColor(color))
    p.drawText(QPointF(x, y), value)


def real_size_sheet(renderer: IconRenderer, out: Path) -> None:
    row_h, label_w = 76, 330
    strip_w = sum(REAL_SIZES) + 12 * len(REAL_SIZES) + 12
    width = label_w + 2 * (strip_w + 2 * 70 + 30)
    height = 50 + row_h * len(TEST_CASES)
    sheet = QImage(width, height, QImage.Format.Format_ARGB32)
    sheet.fill(QColor("#FFFFFF"))
    p = QPainter(sheet)
    text(p, 10, 22, "Alle Referenzkombinationen in echter Pixelgröße (1:1): 16 20 24 32 48 64 px | Min-Frame 16/24 px",
         bold=True)
    for row, case in enumerate(TEST_CASES):
        a = case.appearance()
        y = 40 + row * row_h
        definition = GENERIC_PRESETS.get(a.animation)
        text(p, 10, y + 26, case.name, bold=True)
        text(p, 10, y + 44, f"{a.background_color} / {a.symbol_color}{' +Ext' if a.symbol_ext else ''}"
                            f" · {a.animation} · {contrast_ratio(a.background_color, a.symbol_color):.2f}:1",
             size=9)
        x = label_w
        for surrounding in SURROUNDINGS.values():
            p.fillRect(int(x), int(y), strip_w + 2 * 70 + 10, row_h - 8, QColor(surrounding))
            cx = x + 12
            for size in REAL_SIZES:
                p.drawImage(int(cx), int(y + (row_h - 8 - size) / 2), renderer.render_image(a, size))
                cx += size + 12
            if definition is not None:
                cx += 10
                for size in (16, 24):
                    img = renderer.render_image(a, size, background_opacity=definition.min_opacity)
                    p.drawImage(int(cx), int(y + (row_h - 8 - size) / 2), img)
                    cx += size + 20
            x += strip_w + 2 * 70 + 30
    p.end()
    sheet.save(str(out))


def zoom_sheet(renderer: IconRenderer, out: Path) -> None:
    cell = sum(s * ZOOM for s in ZOOM_SIZES) + 10 * len(ZOOM_SIZES)
    row_h = 24 * ZOOM + 40
    width = 2 * (cell + 30) + 20
    sheet = QImage(width, 30 + row_h * len(TEST_CASES), QImage.Format.Format_ARGB32)
    sheet.fill(QColor("#FFFFFF"))
    p = QPainter(sheet)
    text(p, 10, 20, f"16/20/24 px, {ZOOM}x vergrößert (Nearest Neighbour), links hell, rechts dunkel", bold=True)
    for row, case in enumerate(TEST_CASES):
        a = case.appearance()
        y = 30 + row * row_h
        text(p, 10, y + 16, f"{case.name}  ({a.background_color} / {a.symbol_color}"
                            f"{' +Ext' if a.symbol_ext else ''}, {a.animation})", bold=True)
        x = 10
        for surrounding in SURROUNDINGS.values():
            p.fillRect(x, y + 22, cell + 20, 24 * ZOOM + 12, QColor(surrounding))
            cx = x + 10
            for size in ZOOM_SIZES:
                img = renderer.render_image(a, size).scaled(size * ZOOM, size * ZOOM)
                p.drawImage(cx, y + 28, img)
                cx += size * ZOOM + 10
            x += cell + 30
    p.end()
    sheet.save(str(out))


def single_icons(renderer: IconRenderer, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for case in TEST_CASES:
        for size in renderer.sizes:
            renderer.render_image(case.appearance(), size).save(str(directory / f"{slug(case.name)}_{size}.png"))


def curves(out_png: Path, out_csv: Path) -> None:
    rows = []
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["preset", "t_ms", "opacity", "finished"])
        for name, d in GENERIC_PRESETS.items():
            span = (d.repetitions or 2) * d.period_ms + 200
            for t in range(0, span + 1, 10):
                s = sample_animation(d, t)
                writer.writerow([name, t, f"{s.opacity:.4f}", s.finished])
                rows.append((name, t, s.opacity))
    width, plot_h = 1200, 160
    img = QImage(width, 40 + len(GENERIC_PRESETS) * (plot_h + 40), QImage.Format.Format_ARGB32)
    img.fill(QColor("#FFFFFF"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    text(p, 10, 22, "Hintergrund-Deckkraft über die Zeit (aus monotoner Zeit berechnet, 10-ms-Raster)", bold=True)
    for i, (name, d) in enumerate(GENERIC_PRESETS.items()):
        top = 40 + i * (plot_h + 40)
        span = (d.repetitions or 2) * d.period_ms + 200
        area = QRectF(60, top + 20, width - 80, plot_h - 30)
        p.setPen(QPen(QColor("#BBBBBB"), 1))
        p.drawRect(area)
        for level in (0.0, d.min_opacity, d.max_opacity, 1.0):
            y = area.bottom() - level * area.height()
            p.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            text(p, 10, y + 4, f"{level:.2f}", "#666666", 8)
        pts = [QPointF(area.left() + t / span * area.width(), area.bottom() - o * area.height())
               for n, t, o in rows if n == name]
        p.setPen(QPen(QColor("#1565C0"), 2))
        p.drawPolyline(QPolygonF(pts))
        text(p, 60, top + 14, f"{name}: min={d.min_opacity} max={d.max_opacity} period={d.period_ms} ms "
                              f"hold={d.hold_max_ms} ms {d.transition} repetitions={d.repetitions}  "
                              f"(x-Achse 0 … {span} ms)", bold=True, size=10)
    p.end()
    img.save(str(out_png))


def contrast_table(out: Path) -> None:
    lines = ["| Testfall | Hintergrund | Symbol | Ext | Animation | Kontrast Bg/Symbol | Bg vs. hell | Bg vs. dunkel |",
             "|---|---|---|---|---|---|---|---|"]
    for case in TEST_CASES:
        a = case.appearance()
        lines.append(
            f"| {case.name} | {a.background_color} | {a.symbol_color} | {'ja' if a.symbol_ext else 'nein'} | "
            f"{a.animation} | {contrast_ratio(a.background_color, a.symbol_color):.2f} | "
            f"{contrast_ratio(a.background_color, SURROUNDINGS['hell']):.2f} | "
            f"{contrast_ratio(a.background_color, SURROUNDINGS['dunkel']):.2f} |"
        )
    out.write_text("WCAG-Luminanzkontrast (1 … 21). Kein Maß für Farbtonunterschiede, keine "
                   "Farbblindheitsaussage.\n\n" + "\n".join(lines) + "\n", encoding="utf-8")


def timings(renderer: IconRenderer, out: Path) -> None:
    a = TEST_CASES[8].appearance()
    n = 200
    start = time.perf_counter()
    for i in range(n):
        renderer.render_icon(a, background_opacity=0.2 + 0.8 * (i % 100) / 100, cache=False)
    uncached = (time.perf_counter() - start) / n * 1000
    renderer.render_icon(a)
    start = time.perf_counter()
    for _ in range(n):
        renderer.render_icon(a)
    cached = (time.perf_counter() - start) / n * 1000
    out.write_text(f"QIcon mit {len(renderer.sizes)} Pixmaps {renderer.sizes}\n"
                   f"ungecachter Frame: {uncached:.3f} ms (Mittel über {n})\n"
                   f"gecachter Frame:   {cached:.3f} ms (Mittel über {n})\n", encoding="utf-8")


def main() -> int:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "arbeitsdateien" / "01_engine" / "nachweise" / "visuell"
    target.mkdir(parents=True, exist_ok=True)
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])  # noqa: F841
    renderer = IconRenderer()
    real_size_sheet(renderer, target / "kombinationen_echte_groesse.png")
    zoom_sheet(renderer, target / "kombinationen_vergroessert.png")
    single_icons(renderer, target / "einzelicons")
    curves(target / "animationskurven.png", target / "animationskurven.csv")
    contrast_table(target / "kontraste.md")
    timings(renderer, target / "render_zeiten.txt")
    print(f"Visuelle Nachweise -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
