"""Animated splash: the logo reveals through a clip while loading starts."""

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
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QRadialGradient
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app import APP_VERSION
from app.ui.components import icons
from app.ui.components.aurora import AuroraPanel
from app.ui.components.wordmark import Wordmark
from app.ui.theme.colors import palette


class RevealLogo(QWidget):
    """Paints a soft radial glow and reveals the mark top-down."""

    def __init__(self, size: int = 132, parent=None) -> None:
        super().__init__(parent)
        self._progress = 0.0
        self.setFixedSize(size + 60, size + 60)
        self._size = size

    def _get_progress(self) -> float:
        return self._progress

    def _set_progress(self, value: float) -> None:
        self._progress = max(0.0, min(1.0, value))
        self.update()

    progress = Property(float, _get_progress, _set_progress)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        glow = QRadialGradient(self.rect().center(), self.width() * 0.5)
        color = QColor(active.accent)
        color.setAlpha(70)
        glow.setColorAt(0.0, color)
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(self.rect(), glow)

        painter.setClipRect(
            QRectF(0, 0, self.width(), self.height() * self._progress)
        )
        logo = icons.logo_pixmap(self._size)
        x = (self.width() - self._size) // 2
        y = (self.height() - self._size) // 2
        painter.drawPixmap(x, y, logo)
        painter.end()


class LoadingBar(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._value = 0.0
        self.setFixedSize(220, 5)

    def _get_value(self) -> float:
        return self._value

    def _set_value(self, value: float) -> None:
        self._value = max(0.0, min(1.0, value))
        self.update()

    value = Property(float, _get_value, _set_value)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        track = QRectF(0, 0, self.width(), self.height())
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(active.card))
        painter.drawRoundedRect(track, 2.5, 2.5)
        if self._value > 0:
            fill = QRectF(0, 0, self.width() * self._value, self.height())
            gradient = QLinearGradient(fill.topLeft(), fill.topRight())
            gradient.setColorAt(0.0, QColor(active.accent))
            gradient.setColorAt(1.0, QColor(active.accent_2))
            painter.setBrush(gradient)
            painter.drawRoundedRect(fill, 2.5, 2.5)
        painter.end()


class SplashScreen(AuroraPanel):
    finished = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(0)
        layout.addStretch(1)

        self.logo = RevealLogo(128)
        layout.addWidget(self.logo, alignment=Qt.AlignHCenter)

        layout.addSpacing(10)
        self.wordmark = Wordmark(34)
        layout.addWidget(self.wordmark, alignment=Qt.AlignHCenter)

        tagline = QLabel("Encrypted password vault for Windows")
        tagline.setObjectName("Muted")
        tagline.setAlignment(Qt.AlignCenter)
        layout.addWidget(tagline)

        layout.addSpacing(38)
        self.progress = LoadingBar()
        layout.addWidget(self.progress, alignment=Qt.AlignHCenter)

        layout.addSpacing(16)
        version = QLabel(f"Version {APP_VERSION}")
        version.setObjectName("Faint")
        version.setAlignment(Qt.AlignCenter)
        layout.addWidget(version)
        layout.addStretch(1)

        self._reveal = QPropertyAnimation(self.logo, b"progress", self)
        self._reveal.setDuration(720)
        self._reveal.setStartValue(0.0)
        self._reveal.setEndValue(1.0)
        self._reveal.setEasingCurve(QEasingCurve.OutCubic)

        self._load = QPropertyAnimation(self.progress, b"value", self)
        self._load.setDuration(1350)
        self._load.setStartValue(0.0)
        self._load.setEndValue(1.0)
        self._load.setEasingCurve(QEasingCurve.InOutCubic)
        self._load.finished.connect(lambda: QTimer.singleShot(220, self.finished.emit))

    def refresh_icon(self) -> None:
        self.logo.update()
        self.wordmark.update()

    def refresh_theme(self) -> None:
        self.update()

    def start(self) -> None:
        self.progress.value = 0.0
        self.logo.progress = 0.0
        self._reveal.start()
        self._load.start()

