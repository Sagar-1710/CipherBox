"""Deterministic gradient avatar tiles for entries and the user card."""

from __future__ import annotations

import hashlib

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from app.ui.theme.tokens import AVATAR_GRADIENTS


def gradient_for(text: str) -> tuple[str, str]:
    """Pick a stable gradient pair from a site name (no network, no favicons)."""
    digest = hashlib.sha256((text or "?").strip().casefold().encode("utf-8")).digest()
    return AVATAR_GRADIENTS[digest[0] % len(AVATAR_GRADIENTS)]


class AvatarTile(QWidget):
    """Rounded square tile with a letter and a generated gradient."""

    def __init__(self, text: str = "?", size: int = 44, parent=None, radius: int | None = None) -> None:
        super().__init__(parent)
        self._text = (text or "?").strip()[:1].upper() or "?"
        self._size = size
        self._radius = size * 0.32 if radius is None else radius
        self.setFixedSize(size, size)

    def set_text(self, text: str) -> None:
        self._text = (text or "?").strip()[:1].upper() or "?"
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(0, 0, self._size, self._size)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)

        start, end = gradient_for(self._text)
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0.0, QColor(start))
        gradient.setColorAt(1.0, QColor(end))
        painter.fillPath(path, gradient)

        highlight = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        highlight.setColorAt(0.0, QColor(255, 255, 255, 46))
        highlight.setColorAt(0.55, QColor(255, 255, 255, 0))
        painter.fillPath(path, highlight)

        font = QFont(self.font())
        font.setPixelSize(max(13, int(self._size * 0.4)))
        font.setWeight(QFont.Bold)
        painter.setFont(font)
        painter.setPen(QColor("#FFFFFF"))
        painter.drawText(rect, Qt.AlignCenter, self._text)
        painter.end()
