"""Frameless flat dialogs with a single faint shadow in the light theme."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QEventLoop, QPoint, QRect, Qt
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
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
from app.ui.components.typography import SerifLabel, Divider
from app.ui.theme.colors import palette


class _DialogHeader(QWidget):
    """Draggable header: serif title and a quiet close button."""

    def __init__(self, dialog: QDialog, title: str, parent=None) -> None:
        super().__init__(parent)
        self._dialog = dialog
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        label = SerifLabel(title, 24)
        layout.addWidget(label)
        layout.addStretch(1)

        close = IconButton("win-close", 15, palette().muted, "Close", object_name="CloseButton")
        close.setFixedSize(28, 28)
        close.clicked.connect(dialog.reject)
        layout.addWidget(close)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.button() == Qt.LeftButton and self._dialog.windowHandle() is not None:
            self._dialog.windowHandle().startSystemMove()
            event.accept()
            return
        super().mousePressEvent(event)


class FramelessDialog(QDialog):
    """Flat dialog without a native title bar."""

    def __init__(
        self,
        parent=None,
        title: str = "",
        width: int = 520,
        close_on_outside_click: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._close_on_outside_click = close_on_outside_click
        self._outside_filter_installed = False
        if close_on_outside_click:
            # A modal dialog disables its parent, so clicks outside never
            # arrive. Stay non-modal and block with a nested event loop.
            self.setModal(False)
            self.setWindowModality(Qt.NonModal)
        else:
            self.setModal(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)

        self._card = QFrame()
        self._card.setObjectName("DialogSurface")
        if not palette().is_dark:
            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(16)
            shadow.setOffset(0, 2)
            shadow.setColor(QColor(palette().shadow))
            self._card.setGraphicsEffect(shadow)
        outer.addWidget(self._card)

        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(26, 22, 26, 24)
        card_layout.setSpacing(14)
        card_layout.addWidget(_DialogHeader(self, title))
        card_layout.addWidget(Divider())

        self.content = QVBoxLayout()
        self.content.setSpacing(12)
        card_layout.addLayout(self.content)

        self.setFixedWidth(width + 36)

    def exec(self) -> int:
        """Show the dialog and block until it closes."""
        if not self._close_on_outside_click:
            return super().exec()
        loop = QEventLoop(self)
        self.finished.connect(loop.quit)
        self.show()
        loop.exec()
        return self.result()

    def add_widget(self, widget: QWidget) -> None:
        self.content.addWidget(widget)

    def error_banner(self, text: str = "") -> QLabel:
        banner = QLabel(text)
        banner.setObjectName("ErrorBanner")
        banner.setWordWrap(True)
        banner.hide()
        self.content.addWidget(banner)
        return banner

    # ------------------------------------------------- click-outside closing
    def _card_rect_global(self) -> QRect:
        return QRect(self._card.mapToGlobal(QPoint(0, 0)), self._card.size())

    def _watch_outside_clicks(self, watch: bool) -> None:
        app = QApplication.instance()
        if app is None:
            return
        if watch and not self._outside_filter_installed:
            app.installEventFilter(self)
            self._outside_filter_installed = True
        elif not watch and self._outside_filter_installed:
            app.removeEventFilter(self)
            self._outside_filter_installed = False

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt naming
        if (
            self._close_on_outside_click
            and self.isVisible()
            and event.type() == QEvent.MouseButtonPress
            and hasattr(event, "globalPosition")
        ):
            modal = QApplication.activeModalWidget()
            if QApplication.activePopupWidget() is None and modal in (None, self):
                position = event.globalPosition().toPoint()
                if not self._card_rect_global().contains(position):
                    self.reject()
                    return True
        return super().eventFilter(obj, event)

    def hideEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._watch_outside_clicks(False)
        super().hideEvent(event)

    def showEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().showEvent(event)
        if self._close_on_outside_click:
            self._watch_outside_clicks(True)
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
    dialog = FramelessDialog(parent, title, width=420)
    label = QLabel(message)
    label.setObjectName("Muted")
    label.setWordWrap(True)
    dialog.add_widget(label)

    row = QHBoxLayout()
    row.setSpacing(8)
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
    dialog = FramelessDialog(parent, title, width=380)
    label = QLabel(message)
    label.setObjectName("Muted")
    label.setWordWrap(True)
    dialog.add_widget(label)

    field = QLineEdit()
    field.setPlaceholderText(placeholder)
    field.setMinimumHeight(38)
    dialog.add_widget(field)

    row = QHBoxLayout()
    row.setSpacing(8)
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
