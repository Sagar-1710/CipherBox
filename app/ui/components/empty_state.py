"""Quiet empty states: one line drawing, one line of text, one text button."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.ui.components import icons
from app.ui.components.buttons import AppButton
from app.ui.theme import ui_font
from app.ui.theme.colors import palette


class EmptyState(QWidget):
    """Line illustration, a short sentence and a text action."""

    action_clicked = Signal()
    secondary_clicked = Signal()

    def __init__(
        self,
        illustration: str,
        title: str,
        subtitle: str = "",
        action_text: str | None = None,
        action_icon: str | None = None,
        secondary_text: str | None = None,
        parent=None,
        illustration_size: int = 132,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(0)
        layout.addStretch(1)

        self._illustration = QLabel()
        self._illustration.setAlignment(Qt.AlignCenter)
        self._illustration_name = illustration
        self._illustration_size = illustration_size
        layout.addWidget(self._illustration)
        layout.addSpacing(14)

        self.title = QLabel(title)
        self.title.setFont(ui_font(13))
        self.title.setStyleSheet(f"color: {palette().secondary};")
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setTextFormat(Qt.PlainText)
        self.title.setWordWrap(True)
        layout.addWidget(self.title)

        self.subtitle = QLabel(subtitle)
        self.subtitle.setObjectName("Faint")
        self.subtitle.setAlignment(Qt.AlignCenter)
        self.subtitle.setTextFormat(Qt.PlainText)
        self.subtitle.setWordWrap(True)
        self.subtitle.setMaximumWidth(280)
        layout.addWidget(self.subtitle, alignment=Qt.AlignHCenter)
        self.subtitle.setVisible(bool(subtitle))
        layout.addSpacing(8)

        self.action = AppButton(action_text or "", "link", action_icon, 14, parent=self)
        self.action.clicked.connect(self.action_clicked.emit)
        layout.addWidget(self.action, alignment=Qt.AlignHCenter)
        self.action.setVisible(bool(action_text))

        self.secondary = AppButton(secondary_text or "", "link", parent=self)
        self.secondary.clicked.connect(self.secondary_clicked.emit)
        layout.addWidget(self.secondary, alignment=Qt.AlignHCenter)
        self.secondary.setVisible(bool(secondary_text))
        layout.addStretch(1)

        self.refresh_theme()

    def set_content(
        self,
        illustration: str,
        title: str,
        subtitle: str,
        action_text: str | None = None,
    ) -> None:
        self._illustration_name = illustration
        self.title.setText(title)
        self.subtitle.setText(subtitle)
        self.subtitle.setVisible(bool(subtitle))
        if action_text is not None:
            self.action.setText(action_text)
            self.action.setVisible(bool(action_text))
        self.refresh_theme()

    def refresh_theme(self) -> None:
        self._illustration.setPixmap(
            icons.illustration_pixmap(self._illustration_name, self._illustration_size)
        )
        self.title.setStyleSheet(f"color: {palette().secondary};")

    def refresh_icon(self) -> None:
        self.refresh_theme()
