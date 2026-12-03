"""Splash: flat mark, serif wordmark and a two pixel loading line."""

from __future__ import annotations

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app import APP_VERSION
from app.ui.components import icons
from app.ui.components.wordmark import Wordmark
from app.ui.theme.colors import palette
from app.ui.theme.motion import duration


class LoadingLine(QWidget):
    """A 2 px track that fills in the accent colour."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._value = 0.0
        self.setFixedSize(200, 2)

    def _get_value(self) -> float:
        return self._value

    def _set_value(self, value: float) -> None:
        self._value = max(0.0, min(1.0, value))
        self.update()

    value = Property(float, _get_value, _set_value)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        active = palette()
        painter.fillRect(self.rect(), QColor(active.hairline))
        if self._value > 0:
            painter.fillRect(
                QRectF(0, 0, self.width() * self._value, self.height()),
                QColor(active.accent),
            )
        painter.end()


class SplashScreen(QWidget):
    finished = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(0)
        layout.addStretch(1)

        self.logo = QLabel()
        self.logo.setPixmap(icons.logo_pixmap(84))
        self.logo.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.logo)
        layout.addSpacing(14)

        self.wordmark = Wordmark(31)
        layout.addWidget(self.wordmark, alignment=Qt.AlignHCenter)
        layout.addSpacing(40)

        self.progress = LoadingLine()
        layout.addWidget(self.progress, alignment=Qt.AlignHCenter)
        layout.addSpacing(14)

        version = QLabel(f"Version {APP_VERSION}")
        version.setObjectName("Faint")
        version.setAlignment(Qt.AlignCenter)
        layout.addWidget(version)
        layout.addStretch(1)

        self._load = QPropertyAnimation(self.progress, b"value", self)
        self._load.setDuration(900)
        self._load.setStartValue(0.0)
        self._load.setEndValue(1.0)
        self._load.setEasingCurve(QEasingCurve.InOutCubic)
        self._load.finished.connect(
            lambda: QTimer.singleShot(max(60, duration("fast")), self.finished.emit)
        )

    def refresh_icon(self) -> None:
        self.logo.setPixmap(icons.logo_pixmap(84))
        self.wordmark.update()

    def refresh_theme(self) -> None:
        self.update()

    def start(self) -> None:
        self.progress.value = 0.0
        if duration("panel") == 0:
            self.progress.value = 1.0
            QTimer.singleShot(120, self.finished.emit)
            return
        self._load.start()
