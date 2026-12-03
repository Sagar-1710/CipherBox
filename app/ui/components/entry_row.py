"""Entry list rows: monogram, two lines of text and a hairline."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.core.generator import strength_for
from app.db.models import Entry
from app.ui.components.avatar import Avatar
from app.ui.components.elided import ElidedLabel
from app.ui.theme import ui_font
from app.ui.theme.colors import palette
from app.ui.theme.tokens import TYPE


class StrengthBar(QWidget):
    """A 3 px vertical bar at the row's right edge."""

    def __init__(self, score: int, parent=None) -> None:
        super().__init__(parent)
        self._score = score
        self.setFixedSize(3, 18)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if self._score < 0:
            return
        from app.ui.theme.tokens import STRENGTH_ROLES

        role = STRENGTH_ROLES[min(self._score, len(STRENGTH_ROLES) - 1)]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(getattr(palette(), role)))
        painter.drawRoundedRect(QRectF(0, 0, 3, 18), 1.5, 1.5)
        painter.end()


class EntryRow(QFrame):
    """56 px row: selected background only, hairline below."""

    clicked = Signal(int)

    def __init__(self, entry: Entry, selected: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.entry_id = int(entry.id or 0)
        self._selected = selected
        self._hover = False
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(56)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 14, 0)
        layout.setSpacing(12)

        self._avatar = Avatar(entry.initial, 32)
        layout.addWidget(self._avatar)

        text_column = QVBoxLayout()
        text_column.setContentsMargins(0, 0, 0, 0)
        text_column.setSpacing(1)

        self._name = ElidedLabel(entry.site or "Untitled")
        self._name.setFont(ui_font(TYPE["body"], QFont.Medium))
        self._name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        text_column.addWidget(self._name)

        subtitle = ElidedLabel(entry.username or entry.category or "")
        subtitle.setFont(ui_font(12))
        subtitle.setStyleSheet(f"color: {palette().secondary};")
        subtitle.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        text_column.addWidget(subtitle)
        layout.addLayout(text_column, 1)

        score = strength_for(entry.password)[0] if entry.password else -1
        self._strength = StrengthBar(score)
        layout.addWidget(self._strength, alignment=Qt.AlignVCenter)

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.entry_id)
            event.accept()
            return
        super().mousePressEvent(event)

    def refresh_theme(self) -> None:
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        if self._selected:
            painter.fillRect(self.rect(), QColor(active.selected))
        elif self._hover:
            painter.fillRect(self.rect(), QColor(active.hover))
        painter.setPen(QColor(active.hairline))
        painter.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        painter.end()
        super().paintEvent(event)
