"""The CipherBox wordmark in the bundled serif face."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter
from PySide6.QtWidgets import QWidget

from app.ui.theme import serif_font
from app.ui.theme.colors import palette


class Wordmark(QWidget):
    """Single-colour serif wordmark, no gradient."""

    def __init__(self, size: int = 18, parent=None, color: str | None = None) -> None:
        super().__init__(parent)
        self._size = size
        self._color = color
        self.setFixedHeight(int(size * 1.5))
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def set_color(self, color: str | None) -> None:
        """Pin the wordmark colour, or pass None to follow the theme."""
        self._color = color
        self.update()

    def set_size(self, size: int) -> None:
        self._size = size
        self.setFixedHeight(int(size * 1.5))
        self.updateGeometry()
        self.update()

    def _font(self) -> QFont:
        font = serif_font(self._size)
        font.setLetterSpacing(QFont.AbsoluteSpacing, -0.2)
        return font

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        metrics = QFontMetricsF(self._font())
        return QSize(
            int(metrics.horizontalAdvance("CipherBox")) + 4,
            int(self._size * 1.5),
        )

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        painter.setFont(self._font())
        painter.setPen(QColor(self._color or palette().text))
        painter.drawText(
            QRectF(0, 0, self.width(), self.height()),
            Qt.AlignLeft | Qt.AlignVCenter,
            "CipherBox",
        )
        painter.end()

    def refresh_theme(self) -> None:
        self.update()
