"""Compare the circle profile with a Qt reference at actual pixel sizes."""

from argparse import ArgumentParser
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication

from dynamic_icon_engine import CircleProfile, IconAppearance, IconRenderer


def reference(size, color, border=None):
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(border or "#20242a"), max(2, size // 10) if border else 1))
    painter.setBrush(QColor(color))
    margin = max(2, size // 8)
    painter.drawEllipse(margin, margin, size - 2 * margin, size - 2 * margin)
    painter.end()
    return pixmap.toImage()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    app = QApplication([])
    sizes = (16, 20, 24)
    colors = ("#F4C542", "#176B3A", "#35C759", "#7F8C8D", "#EF4444")
    canvas = QImage(410, 390, QImage.Format.Format_RGB32)
    painter = QPainter(canvas)
    for panel, (background, ink) in enumerate((("#eeeeee", "#171717"), ("#202020", "#eeeeee"))):
        x = 205 * panel
        painter.fillRect(x, 0, 205, canvas.height(), QColor(background))
        painter.setPen(QColor(ink))
        painter.drawText(x + 10, 20, "16 / 20 / 24 px   ·   100 / 20 / 25 %")
        for index, color in enumerate(colors):
            y = 30 + 70 * index
            painter.drawText(x + 10, y + 12, color)
            for col, size in enumerate(sizes):
                renderer = IconRenderer(profile=CircleProfile("#20242a"), sizes=(size,))
                appearance = IconAppearance(color, "#FFFFFF")
                full = renderer.render_image(appearance, size)
                assert full == reference(size, color)
                for row, opacity in enumerate((1.0, .20, .25)):
                    painter.drawImage(x + 78 + 38 * col, y + 20 * row,
                                      renderer.render_image(appearance, size, background_opacity=opacity))
    painter.end()
    for size in (*sizes, 32):
        for border in (None, "#FFFFFF"):
            renderer = IconRenderer(profile=CircleProfile(border or "#20242a", max(2, size // 10) if border else 1))
            for color in colors:
                assert renderer.render_image(IconAppearance(color, "#FFFFFF"), size) == reference(size, color, border)
    if not canvas.save(str(args.output)):
        raise OSError(f"could not save {args.output}")
    print(f"Qt {app.platformName()}: exact static reference match at 16/20/24/32 px, both outlines")


if __name__ == "__main__":
    main()
