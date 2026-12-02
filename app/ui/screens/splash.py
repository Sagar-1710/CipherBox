"""Splash screen shown while the application starts."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer, Signal
from PySide6.QtWidgets import QLabel, QProgressBar, QVBoxLayout, QWidget

from app import APP_NAME, APP_VERSION
from app.ui.components import icons
from app.ui.theme.colors import palette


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
        self.logo.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.logo)

        layout.addSpacing(18)
        self.wordmark = QLabel()
        self.wordmark.setTextFormat(Qt.RichText)
        self.wordmark.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.wordmark)

        tagline = QLabel("Encrypted password vault for Windows")
        tagline.setObjectName("Muted")
        tagline.setAlignment(Qt.AlignCenter)
        layout.addWidget(tagline)

        layout.addSpacing(34)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFixedWidth(220)
        self.progress.setFixedHeight(5)
        layout.addWidget(self.progress, alignment=Qt.AlignHCenter)

        layout.addSpacing(14)
        version = QLabel(f"Version {APP_VERSION}")
        version.setObjectName("Faint")
        version.setAlignment(Qt.AlignCenter)
        layout.addWidget(version)
        layout.addStretch(1)

        self._animation = QPropertyAnimation(self.progress, b"value", self)
        self._animation.setDuration(1300)
        self._animation.setStartValue(0)
        self._animation.setEndValue(100)
        self._animation.setEasingCurve(QEasingCurve.InOutCubic)
        self._animation.finished.connect(
            lambda: QTimer.singleShot(220, self.finished.emit)
        )
        self.refresh_icon()

    def refresh_icon(self) -> None:
        self.logo.setPixmap(icons.logo_pixmap(96))
        active = palette()
        self.wordmark.setText(
            f"<span style='color:{active.text}; font-weight:700; font-size:32px;'>Cipher</span>"
            f"<span style='color:{active.accent}; font-weight:700; font-size:32px;'>Box</span>"
        )

    def start(self) -> None:
        self.progress.setValue(0)
        self._animation.start()
