"""Deterministic avatar tiles and category colours for entries."""

from __future__ import annotations

import hashlib

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from app.ui.theme.colors import palette
from app.ui.theme.tokens import AVATAR_COLORS


def color_for(text: str) -> str:
    """Pick a stable avatar colour from a site or category (no network)."""
    digest = hashlib.sha256((text or "?").strip().casefold().encode("utf-8")).digest()
    return AVATAR_COLORS[digest[0] % len(AVATAR_COLORS)]


def _tint(accent: QColor, base: QColor, alpha: float) -> QColor:
    return QColor(
        round(accent.red() * alpha + base.red() * (1 - alpha)),
        round(accent.green() * alpha + base.green() * (1 - alpha)),
        round(accent.blue() * alpha + base.blue() * (1 - alpha)),
    )


class AvatarTile(QWidget):
    """Rounded tile with a letter on a tinted avatar colour."""

    def __init__(self, text: str = "?", size: int = 44, parent=None, radius: int | None = None) -> None:
        super().__init__(parent)
        self._text = (text or "?").strip()[:1].upper() or "?"
        self._size = size
        self._radius = size * 0.32 if radius is None else radius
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
        rect = QRectF(0, 0, self._size, self._size)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)

        accent = QColor(color_for(self._text))
        if active.name == "light":
            background = _tint(accent, QColor(active.card), 0.15)
            letter = accent.darker(160)
        else:
            background = _tint(accent, QColor(active.card), 0.18)
            letter = accent
        painter.fillPath(path, background)

        font = QFont(self.font())
        font.setPixelSize(max(13, int(self._size * 0.4)))
        font.setWeight(QFont.Bold)
        painter.setFont(font)
        painter.setPen(letter)
        painter.drawText(rect, Qt.AlignCenter, self._text)
        painter.end()
