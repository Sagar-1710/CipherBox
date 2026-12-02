"""Surface components: cards, avatars, chips and dividers."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from app.ui.theme.colors import palette


class Card(QFrame):
    """A rounded surface panel."""

    def __init__(self, parent=None, margins: tuple[int, int, int, int] = (22, 22, 22, 22), spacing: int = 12) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(*margins)
        self.body.setSpacing(spacing)

    def add(self, widget: QWidget) -> None:
        self.body.addWidget(widget)


class Avatar(QWidget):
    """Circular monogram used for entries."""

    def __init__(self, text: str = "?", size: int = 38, parent=None) -> None:
        super().__init__(parent)
        self._text = (text or "?")[:1].upper()
        self._size = size
        self.setFixedSize(size, size)

    def set_text(self, text: str) -> None:
        self._text = (text or "?")[:1].upper()
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(active.accent_soft))
        painter.drawEllipse(QRectF(0, 0, self._size, self._size))
        font = QFont(self.font())
        font.setPixelSize(max(12, int(self._size * 0.4)))
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        painter.setPen(QColor(active.accent_text))
        painter.drawText(self.rect(), Qt.AlignCenter, self._text)
        painter.end()


class Chip(QLabel):
    """Small category pill."""

    def __init__(self, text: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self.setObjectName("Chip")


class Divider(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Divider")
        self.setFixedHeight(1)
        self.setFrameShape(QFrame.NoFrame)
