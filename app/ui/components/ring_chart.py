"""Circular score gauge used by the security report."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QConicalGradient, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from app.ui.theme.colors import palette


class RingChart(QWidget):
    """A donut showing a 0..1 value with a large caption in the middle."""

    def __init__(self, value: float = 0.0, caption: str = "", size: int = 168, parent=None) -> None:
        super().__init__(parent)
        self._value = max(0.0, min(1.0, value))
        self._caption = caption
        self.setFixedSize(size, size)

    def set_value(self, value: float, caption: str = "") -> None:
        self._value = max(0.0, min(1.0, value))
        self._caption = caption
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        thickness = 12
        rect = QRectF(
            thickness / 2 + 2,
            thickness / 2 + 2,
            self.width() - thickness - 4,
            self.height() - thickness - 4,
        )
        painter.setPen(QPen(QColor(active.border_strong), thickness, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(rect, 0, 360 * 16)

        gradient = QConicalGradient(rect.center(), 90)
        gradient.setColorAt(0.0, QColor(active.accent))
        gradient.setColorAt(1.0, QColor(active.accent_2))
        painter.setPen(QPen(gradient, thickness, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(rect, 90 * 16, int(-360 * 16 * self._value))

        font = QFont(self.font())
        font.setPixelSize(34)
        font.setWeight(QFont.Bold)
        painter.setFont(font)
        painter.setPen(QColor(active.text))
        painter.drawText(
            QRectF(0, 0, self.width(), self.height()),
            Qt.AlignCenter,
            f"{round(self._value * 100)}",
        )
        font.setPixelSize(11)
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        painter.setPen(QColor(active.text_muted))
        painter.drawText(
            QRectF(0, self.height() / 2 + 26, self.width(), 18),
            Qt.AlignHCenter | Qt.AlignTop,
            self._caption.upper(),
        )
        painter.end()
