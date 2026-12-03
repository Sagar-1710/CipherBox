"""Small circular countdown for the one-time password row."""

from __future__ import annotations

import time

from PySide6.QtCore import QRectF, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from app.core import totp
from app.ui.theme.colors import palette

PERIOD = 30


class TotpRing(QWidget):
    """A 2 px arc showing the seconds left in the current step."""

    code_changed = Signal(str)

    def __init__(self, size: int = 30, parent=None) -> None:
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

    def refresh_theme(self) -> None:
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(2.5, 2.5, self.width() - 5, self.height() - 5)

        painter.setPen(QPen(QColor(active.hairline), 2))
        painter.drawEllipse(rect)

        span = int(round(-360 * 16 * (self._remaining / PERIOD)))
        painter.setPen(QPen(QColor(active.accent), 2, Qt.SolidLine, Qt.FlatCap))
        painter.drawArc(rect, 90 * 16, span)

        font = QFont(self.font())
        font.setPixelSize(9)
        painter.setFont(font)
        painter.setPen(QColor(active.muted))
        painter.drawText(rect, Qt.AlignCenter, str(self._remaining))
        painter.end()
