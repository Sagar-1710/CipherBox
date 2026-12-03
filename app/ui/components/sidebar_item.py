"""Sidebar navigation items with a gradient active bar and count badges."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton

from app.ui.components import icons
from app.ui.theme.colors import palette
from app.ui.theme.tokens import RADIUS


class SidebarItem(QAbstractButton):
    """44 px navigation row: icon, label, optional dot and count badge."""

    def __init__(
        self,
        title: str,
        icon_name: str | None = None,
        *,
        dot_color: str | None = None,
        checkable: bool = True,
        compact: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._title = title
        self._icon_name = icon_name
        self._dot_color = dot_color
        self._badge: int | None = None
        self._compact = compact
        self._hover = False
        self.setCheckable(checkable)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(44)
        self.setToolTip(title if compact else "")
        self.setFocusPolicy(Qt.StrongFocus)

    # --------------------------------------------------------------- state
    def set_compact(self, compact: bool) -> None:
        self._compact = compact
        self.setToolTip(self._title if compact else "")
        self.update()

    def set_badge(self, count: int | None) -> None:
        self._badge = count
        self.update()

    def set_title(self, title: str) -> None:
        self._title = title
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        return QSize(220, 44)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        return QSize(44, 44)

    def refresh_theme(self) -> None:
        self.update()

    def refresh_icon(self) -> None:
        self.update()

    # -------------------------------------------------------------- events
    def enterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hover = False
        self.update()
        super().leaveEvent(event)

    # ------------------------------------------------------------ painting
    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0, 0, 0, 0)
        path = QPainterPath()
        path.addRoundedRect(rect, RADIUS["button"], RADIUS["button"])

        checked = self.isChecked()
        if checked:
            painter.fillPath(path, QColor(active.accent_soft))
        elif self._hover:
            painter.fillPath(path, QColor(active.card_hover))

        if checked:
            bar = QRectF(rect.left() + 0.5, rect.top() + 11, 3, rect.height() - 22)
            gradient = QLinearGradient(bar.topLeft(), bar.bottomLeft())
            gradient.setColorAt(0.0, QColor(active.accent))
            gradient.setColorAt(1.0, QColor(active.accent_2))
            painter.setPen(Qt.NoPen)
            painter.setBrush(gradient)
            painter.drawRoundedRect(bar, 1.5, 1.5)

        if self.hasFocus():
            focus = QColor(active.accent_2)
            focus.setAlpha(160)
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(focus, 1.2))
            painter.drawRoundedRect(rect.adjusted(2, 2, -2, -2), 10, 10)

        icon_x = 21.0 if self._compact else 16.0
        if self._compact:
            icon_x = (rect.width() - 20) / 2

        if self._dot_color:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(self._dot_color))
            dot_size = 8
            painter.drawEllipse(
                QRectF(icon_x + 6, rect.center().y() - dot_size / 2, dot_size, dot_size)
            )
        elif self._icon_name:
            color = active.accent if checked else (active.text if self._hover else active.text_muted)
            icon = (
                icons.duotone_icon(self._icon_name, color, 20)
                if checked
                else icons.icon(self._icon_name, color, 20)
            )
            icon.paint(painter, int(icon_x), int(rect.center().y() - 10), 20, 20)

        if not self._compact:
            font = QFont(self.font())
            font.setPixelSize(13)
            font.setWeight(QFont.DemiBold if checked else QFont.Medium)
            painter.setFont(font)
            painter.setPen(
                QColor(
                    active.accent_text
                    if checked
                    else (active.text if self._hover else active.text_muted)
                )
            )
            text_rect = QRectF(46, rect.top(), rect.width() - 46 - 46, rect.height())
            painter.drawText(
                text_rect,
                Qt.AlignLeft | Qt.AlignVCenter,
                painter.fontMetrics().elidedText(
                    self._title, Qt.ElideRight, int(text_rect.width())
                ),
            )

            if self._badge is not None:
                badge_text = str(self._badge)
                font.setPixelSize(11)
                font.setWeight(QFont.DemiBold)
                painter.setFont(font)
                width = max(22, painter.fontMetrics().horizontalAdvance(badge_text) + 14)
                badge_rect = QRectF(rect.right() - width - 12, rect.center().y() - 10, width, 20)
                painter.setPen(Qt.NoPen)
                painter.setBrush(
                    QColor(active.accent_soft) if checked else QColor(active.card)
                )
                painter.drawRoundedRect(badge_rect, 10, 10)
                painter.setPen(QColor(active.accent_text if checked else active.text_muted))
                painter.drawText(badge_rect, Qt.AlignCenter, badge_text)
        painter.end()
