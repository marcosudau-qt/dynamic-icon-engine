from __future__ import annotations

import os
import sys

# Headless by default; set DIE_TEST_NATIVE=1 to run the suite on the native platform plugin.
if os.environ.get("DIE_TEST_NATIVE") != "1":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication(sys.argv[:1])
    yield app


class FakeClock:
    """Deterministic monotonic millisecond clock."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, ms: float) -> None:
        self.now += ms


@pytest.fixture
def clock():
    return FakeClock()


def make_shape(width: int, height: int, rect: QRect, *, ellipse: bool = False) -> QImage:
    """Neutral test shape: opaque rectangle/ellipse on a transparent canvas."""
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(QColor(0, 0, 0, 0))
    painter = QPainter(image)
    painter.setPen(QColor(0, 0, 0, 0))
    painter.setBrush(QColor(10, 200, 30, 255))
    if ellipse:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.drawEllipse(rect)
    else:
        painter.fillRect(rect, QColor(10, 200, 30, 255))
    painter.end()
    return image


def rgba(image: QImage, x: int, y: int) -> tuple[int, int, int, int]:
    c = image.pixelColor(x, y)
    return c.red(), c.green(), c.blue(), c.alpha()
