"""Frameless 40 px title bar with the CipherBox wordmark and window controls."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from app.ui.components import icons
from app.ui.components.buttons import IconButton
from app.ui.theme.colors import palette


class TitleBar(QFrame):
    """Custom title bar; dragging and double-click are handled here."""

    def __init__(self, window: QWidget, title: str = "CipherBox", parent=None) -> None:
        super().__init__(parent)
        self._window = window
        self.setObjectName("TitleBar")
        self.setFixedHeight(40)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 8, 0)
        layout.setSpacing(9)

        self._logo = QLabel()
        self._logo.setPixmap(icons.logo_pixmap(18))
        layout.addWidget(self._logo)

        self._context = QLabel(title)
        self._context.setObjectName("Caption")
        layout.addWidget(self._context)

        layout.addStretch(1)

        self._minimize = IconButton("win-minimize", 15, palette().text_muted, "Minimize")
        self._maximize = IconButton("win-maximize", 14, palette().text_muted, "Maximize")
        self._close = IconButton(
            "win-close", 15, palette().text_muted, "Close", object_name="CloseButton"
        )
        for button in (self._minimize, self._maximize, self._close):
            button.setFixedSize(32, 26)
            layout.addWidget(button)

        self._minimize.clicked.connect(self._window.showMinimized)
        self._maximize.clicked.connect(self.toggle_maximize)
        self._close.clicked.connect(self._window.close)

    def update_theme(self) -> None:
        self.update()

    def refresh_icon(self) -> None:
        self._logo.setPixmap(icons.logo_pixmap(18))
        self.update_theme()

    def refresh_theme(self) -> None:
        self.update()

    def toggle_maximize(self) -> None:
        if self._window.isMaximized():
            self._window.showNormal()
        else:
            self._window.showMaximized()
        self.sync_maximize()

    def sync_maximize(self) -> None:
        maximized = self._window.isMaximized()
        self._maximize.set_icon_name("win-restore" if maximized else "win-maximize")
        self._maximize.setToolTip("Restore" if maximized else "Maximize")

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.button() == Qt.LeftButton:
            handle = self._window.windowHandle()
            if handle is not None:
                handle.startSystemMove()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.button() == Qt.LeftButton:
            self.toggle_maximize()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
