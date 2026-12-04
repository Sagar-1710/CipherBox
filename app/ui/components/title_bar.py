"""Frameless title bar: quiet app name and minimal window controls."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from app.ui.components import icons
from app.ui.components.buttons import IconButton
from app.ui.theme.colors import palette


class _WindowButton(IconButton):
    """Window control whose icon follows the hover background."""

    def __init__(self, name: str, tooltip: str, danger: bool = False) -> None:
        self._danger = danger
        super().__init__(name, 15, palette().muted, tooltip)
        self.setFixedSize(34, 28)

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if self._danger:
            self.set_color(palette().on_accent)
        else:
            self.set_color(palette().text)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self.set_color(palette().muted)
        super().leaveEvent(event)

    def refresh_icon(self) -> None:
        # Keep the hover colour while the pointer is inside the button.
        if getattr(self, "_danger", False) and self.underMouse():
            self.setIcon(icons.icon(self._icon_name, palette().on_accent, self._icon_size))
            return
        super().refresh_icon()


class TitleBar(QFrame):
    """Custom title bar; dragging and double-click are handled here."""

    def __init__(self, window: QWidget, title: str = "CipherBox", parent=None) -> None:
        super().__init__(parent)
        self._window = window
        self.setObjectName("TitleBar")
        self.setFixedHeight(40)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 8, 0)
        layout.setSpacing(8)

        self._logo = QLabel()
        self._logo.setPixmap(icons.logo_pixmap(16))
        layout.addWidget(self._logo)

        self._context = QLabel(title)
        self._context.setObjectName("Faint")
        layout.addWidget(self._context)

        layout.addStretch(1)

        self._minimize = _WindowButton("win-minimize", "Minimize")
        self._maximize = _WindowButton("win-maximize", "Maximize")
        self._close = _WindowButton("win-close", "Close", danger=True)
        self._close.setObjectName("CloseButton")
        for button in (self._minimize, self._maximize, self._close):
            # Mouse-only controls: never take keyboard focus, never show a ring.
            button.setFocusPolicy(Qt.NoFocus)
            layout.addWidget(button)

        self._minimize.clicked.connect(self._window.showMinimized)
        self._maximize.clicked.connect(self.toggle_maximize)
        self._close.clicked.connect(self._window.close)

    def refresh_icon(self) -> None:
        self._logo.setPixmap(icons.logo_pixmap(16))
        for button in (self._minimize, self._maximize, self._close):
            button.refresh_theme()

    def refresh_theme(self) -> None:
        self.refresh_icon()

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
