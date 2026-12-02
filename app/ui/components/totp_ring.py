"""Circular TOTP countdown ring with the current six-digit code."""

from __future__ import annotations

import math
import time

from PySide6.QtCore import QRectF, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QConicalGradient, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from app.core import totp
from app.ui.theme.colors import palette

PERIOD = 30


class TotpRing(QWidget):
    """Paints a 30 second arc and emits a fresh code every step."""

    code_changed = Signal(str)

    def __init__(self, size: int = 46, parent=None) -> None:
        super().__init__(parent)
        self._secret = ""
        self._code = ""
        self._remaining = PERIOD
        self.setFixedSize(size, size)
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._tick)
        self.hide()

    def set_secret(self, secret: str) -> None:
        self._secret = secret or ""
        if not self._secret:
            self._timer.stop()
            self.hide()
            return
        self.show()
        self._tick()
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def _tick(self) -> None:
        if not self._secret:
            return
        self._remaining = PERIOD - int(time.time()) % PERIOD
        try:
            code = totp.current_code(self._secret)
        except Exception:
            code = ""
        if code != self._code:
            self._code = code
            self.code_changed.emit(code)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(6, 6, self.width() - 12, self.height() - 12)

        painter.setPen(QPen(QColor(active.border_strong), 4, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(rect, 0, 360 * 16)

        gradient = QConicalGradient(rect.center(), 90)
        gradient.setColorAt(0.0, QColor(active.accent))
        gradient.setColorAt(1.0, QColor(active.accent_2))
        span = int(round(-360 * 16 * (self._remaining / PERIOD)))
        painter.setPen(QPen(gradient, 4, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(rect, 90 * 16, span)

        font = QFont(self.font())
        font.setPixelSize(13)
        font.setWeight(QFont.DemiBold)
        painter.setFont(font)
        painter.setPen(QColor(active.text))
        painter.drawText(rect, Qt.AlignCenter, str(self._remaining))
        painter.end()
