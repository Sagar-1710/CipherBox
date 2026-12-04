"""Small typographic primitives shared by every screen."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QLabel

from app.ui.theme import mono_font, serif_font, ui_font
from app.ui.theme.colors import palette


class CapsLabel(QLabel):
    """11 px uppercase label with 0.8 px letter spacing."""

    def __init__(self, text: str = "", parent=None) -> None:
        super().__init__(text.upper(), parent)
        font = ui_font(11, QFont.Medium)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 0.8)
        self.setFont(font)
        self._apply_color()

    def _apply_color(self) -> None:
        self.setStyleSheet(f"color: {palette().muted};")

    def refresh_theme(self) -> None:
        self._apply_color()


class SerifLabel(QLabel):
    """Serif heading in the primary ink colour."""

    def __init__(self, text: str = "", size: int = 26, parent=None) -> None:
        super().__init__(text, parent)
        self.setFont(serif_font(size, QFont.Normal))


class MonoLabel(QLabel):
    """Monospaced value used for passwords and codes."""

    def __init__(self, text: str = "", size: int = 14, parent=None) -> None:
        super().__init__(text, parent)
        self.setFont(mono_font(size))
        self.setTextInteractionFlags(Qt.TextSelectableByMouse)


class Divider(QFrame):
    """One pixel hairline."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Divider")
        self.setFrameShape(QFrame.NoFrame)
        self.setFixedHeight(1)
