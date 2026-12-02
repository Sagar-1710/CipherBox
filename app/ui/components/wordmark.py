"""The CipherBox wordmark, with the gradient on "Box"."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from app.ui.theme.colors import palette


class Wordmark(QWidget):
    def __init__(self, size: int = 16, parent=None) -> None:
        super().__init__(parent)
        self._size = size
        self.setFixedHeight(int(size * 1.7))
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def set_size(self, size: int) -> None:
        self._size = size
        self.setFixedHeight(int(size * 1.7))
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        font = QFont(self.font())
        font.setPixelSize(self._size)
        font.setWeight(QFont.Bold)
        metrics = QFontMetricsF(font)
        return QSize(
            int(metrics.horizontalAdvance("CipherBox")) + 4,
            int(self._size * 1.7),
        )

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        font = QFont(self.font())
        font.setPixelSize(self._size)
        font.setWeight(QFont.Bold)
        font.setLetterSpacing(QFont.AbsoluteSpacing, -0.3)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        painter.setFont(font)
        metrics = QFontMetricsF(font)
        baseline = (self.height() + metrics.ascent() - metrics.descent()) / 2

        painter.setPen(QColor(active.text))
        painter.drawText(QRectF(0, 0, self.width(), self.height()), Qt.AlignLeft | Qt.AlignVCenter, "Cipher")

        offset = metrics.horizontalAdvance("Cipher")
        path = QPainterPath()
        path.addText(offset, baseline, font, "Box")
        gradient = QLinearGradient(offset, 0, self.width(), self.height())
        gradient.setColorAt(0.0, QColor(active.accent))
        gradient.setColorAt(1.0, QColor(active.accent_2))
        painter.fillPath(path, gradient)
        painter.end()

    def refresh_theme(self) -> None:
        self.update()
