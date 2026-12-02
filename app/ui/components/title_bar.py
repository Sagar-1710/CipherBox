"""Frameless title bar with the CipherBox wordmark and window controls."""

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
        self.setFixedHeight(46)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 8, 0)
        layout.setSpacing(9)

        self._logo = QLabel()
        self._logo.setPixmap(icons.logo_pixmap(22))
        layout.addWidget(self._logo)

        self._wordmark = QLabel()
        self._wordmark.setTextFormat(Qt.RichText)
        layout.addWidget(self._wordmark)

        self._context = QLabel(title)
        self._context.setObjectName("Caption")
        self._context.hide()
        layout.addWidget(self._context)

        layout.addStretch(1)

        self._minimize = IconButton("win-minimize", 16, palette().text_muted, "Minimize")
        self._maximize = IconButton("win-maximize", 15, palette().text_muted, "Maximize")
        self._close = IconButton(
            "win-close", 16, palette().text_muted, "Close", object_name="CloseButton"
        )
        for button in (self._minimize, self._maximize, self._close):
            button.setFixedSize(34, 30)
            layout.addWidget(button)

        self._minimize.clicked.connect(self._window.showMinimized)
        self._maximize.clicked.connect(self.toggle_maximize)
        self._close.clicked.connect(self._window.close)

        self.update_theme()

    def update_theme(self) -> None:
        active = palette()
        self._wordmark.setText(
            f"<span style='color:{active.text}; font-weight:700; font-size:13px;'>Cipher</span>"
            f"<span style='color:{active.accent}; font-weight:700; font-size:13px;'>Box</span>"
        )

    def refresh_icon(self) -> None:
        self._logo.setPixmap(icons.logo_pixmap(22))
        self.update_theme()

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
