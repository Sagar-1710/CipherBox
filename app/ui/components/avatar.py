"""Monogram circles drawn with a hairline ring."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from app.ui.theme.colors import monogram_color, palette
from app.ui.theme import serif_font


def color_for(text: str) -> str:
    """Stable earthy colour for a name or category (no network)."""
    return monogram_color(text)


class Avatar(QWidget):
    """Circular monogram: hairline ring, serif letter in its palette colour."""

    def __init__(self, text: str = "?", size: int = 32, parent=None) -> None:
        super().__init__(parent)
        self._text = (text or "?").strip()[:1].upper() or "?"
        self._size = size
        self.setFixedSize(size, size)

    def set_text(self, text: str) -> None:
        self._text = (text or "?").strip()[:1].upper() or "?"
        self.update()

    def refresh_theme(self) -> None:
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(0.5, 0.5, self._size - 1, self._size - 1)
        painter.setPen(QPen(QColor(active.hairline_strong), 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(rect)

        font = serif_font(max(11, int(self._size * 0.46)))
        font.setWeight(QFont.Normal)
        painter.setFont(font)
        painter.setPen(QColor(monogram_color(self._text)))
        painter.drawText(QRectF(0, 0, self._size, self._size), Qt.AlignCenter, self._text)
        painter.end()


# Kept as an alias for code written against the previous widget name.
AvatarTile = Avatar
