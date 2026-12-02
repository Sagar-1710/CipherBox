"""Frameless dialogs used for generator, settings and confirmations."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.buttons import AppButton, IconButton
from app.ui.theme.colors import palette


class _DialogHeader(QWidget):
    """Draggable header row inside the dialog card."""

    def __init__(self, dialog: QDialog, title: str, parent=None) -> None:
        super().__init__(parent)
        self._dialog = dialog
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        label = QLabel(title)
        label.setObjectName("Heading")
        layout.addWidget(label)
        layout.addStretch(1)

        close = IconButton("win-close", 16, palette().text_muted, "Close")
        close.setFixedSize(30, 30)
        close.clicked.connect(dialog.reject)
        layout.addWidget(close)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.button() == Qt.LeftButton and self._dialog.windowHandle() is not None:
            self._dialog.windowHandle().startSystemMove()
            event.accept()
            return
        super().mousePressEvent(event)


class FramelessDialog(QDialog):
    """Rounded, shadowed dialog without the native title bar."""

    def __init__(self, parent=None, title: str = "", width: int = 520) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)

        self._card = QFrame()
        self._card.setObjectName("DialogCard")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(48)
        shadow.setOffset(0, 16)
        shadow.setColor(QColor(0, 0, 0, 150))
        self._card.setGraphicsEffect(shadow)
        outer.addWidget(self._card)

        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(26, 22, 26, 24)
        card_layout.setSpacing(16)
        card_layout.addWidget(_DialogHeader(self, title))

        self.content = QVBoxLayout()
        self.content.setSpacing(14)
        card_layout.addLayout(self.content)

        self.setFixedWidth(width + 48)

    def add_widget(self, widget: QWidget) -> None:
        self.content.addWidget(widget)

    def error_banner(self, text: str = "") -> QLabel:
        banner = QLabel(text)
        banner.setObjectName("ErrorBanner")
        banner.setWordWrap(True)
        banner.hide()
        self.content.addWidget(banner)
        return banner

    def showEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().showEvent(event)
        parent = self.parentWidget()
        screen = QGuiApplication.screenAt(self.pos()) or QGuiApplication.primaryScreen()
        if screen is None:
            return
        if parent is not None and parent.isVisible():
            target = parent.window().geometry().center()
        else:
            target = screen.availableGeometry().center()
        frame = self.frameGeometry()
        frame.moveCenter(target)
        available = screen.availableGeometry()
        x = min(max(frame.left(), available.left() + 12), available.right() - frame.width() - 12)
        y = min(max(frame.top(), available.top() + 12), available.bottom() - frame.height() - 12)
        self.move(x, y)


def confirm(
    parent: QWidget | None,
    title: str,
    message: str,
    confirm_text: str = "Confirm",
    danger: bool = True,
) -> bool:
    """Show a modal confirmation dialog and return True when accepted."""
    dialog = FramelessDialog(parent, title, width=440)
    label = QLabel(message)
    label.setObjectName("Muted")
    label.setWordWrap(True)
    dialog.add_widget(label)

    row = QHBoxLayout()
    row.setSpacing(10)
    row.addStretch(1)
    cancel = AppButton("Cancel", "ghost")
    accept = AppButton(confirm_text, "dangerSolid" if danger else "primary")
    cancel.clicked.connect(dialog.reject)
    accept.clicked.connect(dialog.accept)
    row.addWidget(cancel)
    row.addWidget(accept)
    dialog.content.addLayout(row)

    accept.setDefault(True)
    return dialog.exec() == QDialog.Accepted


def prompt_text(
    parent: QWidget | None,
    title: str,
    message: str,
    placeholder: str = "",
    confirm_text: str = "Create",
) -> str | None:
    """Ask for one line of text. Returns None when cancelled."""
    dialog = FramelessDialog(parent, title, width=420)
    label = QLabel(message)
    label.setObjectName("Muted")
    label.setWordWrap(True)
    dialog.add_widget(label)

    field = QLineEdit()
    field.setPlaceholderText(placeholder)
    field.setMinimumHeight(44)
    dialog.add_widget(field)

    row = QHBoxLayout()
    row.setSpacing(10)
    row.addStretch(1)
    cancel = AppButton("Cancel", "ghost")
    accept = AppButton(confirm_text, "primary")
    cancel.clicked.connect(dialog.reject)
    accept.clicked.connect(dialog.accept)
    field.returnPressed.connect(dialog.accept)
    row.addWidget(cancel)
    row.addWidget(accept)
    dialog.content.addLayout(row)

    field.setFocus()
    if dialog.exec() == QDialog.Accepted:
        return field.text().strip()
    return None
