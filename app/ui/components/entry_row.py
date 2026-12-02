"""Entry list card: avatar, text, strength hint and hover quick actions."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from app.core.generator import strength_for
from app.db.models import Entry
from app.ui.components.aurora import draw_gradient_border
from app.ui.components.avatar import AvatarTile
from app.ui.components.buttons import IconButton
from app.ui.components.elided import ElidedLabel
from app.ui.theme.colors import palette
from app.ui.theme.tokens import RADIUS, STRENGTH_COLORS


class MiniStrength(QWidget):
    """Three tiny bars hinting at the stored password's strength."""

    def __init__(self, score: int, parent=None) -> None:
        super().__init__(parent)
        self._score = score
        self.setFixedSize(34, 10)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        colors = [STRENGTH_COLORS[0], STRENGTH_COLORS[1], STRENGTH_COLORS[3]]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        filled = 0 if self._score < 0 else min(3, self._score // 2 + 1)
        for index in range(3):
            color = QColor(colors[min(index, filled - 1)]) if index < filled else QColor(active.border_strong)
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(index * 12, 2, 10, 5), 2.5, 2.5)
        painter.end()


class EntryCard(QFrame):
    """72 px row with a 16 px radius, selection gradient and hover actions."""

    clicked = Signal(int)
    copy_username = Signal(int)
    copy_password = Signal(int)
    star_toggled = Signal(int)

    def __init__(self, entry: Entry, selected: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.entry_id = entry.id
        self._selected = selected
        self._hover = False
        self._favorite = bool(entry.favorite)
        self.setObjectName("EntryCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(72)
        self.setStyleSheet("QFrame#EntryCard { background: transparent; border: none; }")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 10, 10)
        layout.setSpacing(12)

        self._avatar = AvatarTile(entry.initial, 44)
        layout.addWidget(self._avatar)

        text_column = QVBoxLayout()
        text_column.setSpacing(3)
        text_column.setContentsMargins(0, 0, 0, 0)

        title = ElidedLabel(entry.site or "Untitled")
        title.setStyleSheet("font-weight: 600; font-size: 14px;")
        title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        text_column.addWidget(title)

        subtitle_text = entry.username or entry.category or "No username"
        subtitle = ElidedLabel(subtitle_text)
        subtitle.setObjectName("Caption")
        subtitle.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        text_column.addWidget(subtitle)
        layout.addLayout(text_column, 1)

        score = strength_for(entry.password)[0] if entry.password else -1
        if score >= 0:
            layout.addWidget(MiniStrength(score), alignment=Qt.AlignVCenter)

        self._star = IconButton(
            "star-filled" if entry.favorite else "star",
            15,
            palette().warning if entry.favorite else palette().text_faint,
            "Remove from favorites" if entry.favorite else "Add to favorites",
            parent=self,
        )
        self._star.setFixedSize(28, 28)
        self._star.clicked.connect(lambda: self.star_toggled.emit(self.entry_id))
        layout.addWidget(self._star)
        self._star.setVisible(entry.favorite)

        self._quick = QWidget(self)
        self._quick.setFixedWidth(58)
        quick_layout = QHBoxLayout(self._quick)
        quick_layout.setContentsMargins(0, 0, 0, 0)
        quick_layout.setSpacing(2)
        copy_user = IconButton("user", 15, palette().text_muted, "Copy username", parent=self._quick)
        copy_user.setFixedSize(28, 28)
        copy_user.clicked.connect(lambda: self.copy_username.emit(self.entry_id))
        copy_pass = IconButton("copy", 15, palette().text_muted, "Copy password", parent=self._quick)
        copy_pass.setFixedSize(28, 28)
        copy_pass.clicked.connect(lambda: self.copy_password.emit(self.entry_id))
        quick_layout.addWidget(copy_user)
        quick_layout.addWidget(copy_pass)
        self._quick.setVisible(True)
        copy_user.setVisible(False)
        copy_pass.setVisible(False)
        self._quick_buttons = (copy_user, copy_pass)
        layout.addWidget(self._quick)

    # --------------------------------------------------------------- events
    def enterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hover = True
        for button in self._quick_buttons:
            button.setVisible(True)
        self._star.setVisible(True)
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hover = False
        for button in self._quick_buttons:
            button.setVisible(False)
        self._star.setVisible(self._favorite)
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.entry_id)
            event.accept()
            return
        super().mousePressEvent(event)

    # ------------------------------------------------------------ painting
    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, RADIUS["card"], RADIUS["card"])

        if self._selected:
            painter.fillPath(path, QColor(active.card))
        elif self._hover:
            painter.fillPath(path, QColor(active.card_hover))

        if self._selected:
            draw_gradient_border(painter, rect, RADIUS["card"], active, 1.4)
        painter.end()
        super().paintEvent(event)
