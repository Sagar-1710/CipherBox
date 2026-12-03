"""Plain sidebar rows: icon, label, quiet count and an accent marker."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QAbstractButton

from app.ui.components import icons
from app.ui.theme import ui_font
from app.ui.theme.colors import palette
from app.ui.theme.tokens import RADIUS, TYPE


class SidebarItem(QAbstractButton):
    """40 px navigation row. Selected: soft background and a 2 px clay edge."""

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
        self.setFixedHeight(40)
        self.setToolTip(title if compact else "")
        self.setFocusPolicy(Qt.TabFocus)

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
        return QSize(200, 40)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        return QSize(40, 40)

    def refresh_theme(self) -> None:
        self.update()

    def refresh_icon(self) -> None:
        self.update()

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect())
        checked = self.isChecked()

        if checked:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(active.selected))
            painter.drawRoundedRect(rect, RADIUS["row"], RADIUS["row"])
            painter.setBrush(QColor(active.accent))
            painter.drawRoundedRect(QRectF(0, rect.center().y() - 9, 2, 18), 1, 1)
        elif self._hover:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(active.hover))
            painter.drawRoundedRect(rect, RADIUS["row"], RADIUS["row"])

        icon_x = (rect.width() - 18) / 2 if self._compact else 12.0
        center_y = rect.center().y()

        if self._dot_color:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(self._dot_color))
            painter.drawRoundedRect(QRectF(icon_x + 5, center_y - 4, 8, 8), 1.5, 1.5)
        elif self._icon_name:
            color = active.text if (checked or self._hover) else active.secondary
            icons.icon(self._icon_name, color, 18).paint(
                painter, int(icon_x), int(center_y - 9), 18, 18
            )

        if self._compact:
            painter.end()
            return

        font = ui_font(TYPE["body"], QFont.DemiBold if checked else QFont.Normal)
        painter.setFont(font)
        painter.setPen(QColor(active.text if checked else active.secondary))
        text_rect = QRectF(40, 0, rect.width() - 40 - 44, rect.height())
        painter.drawText(
            text_rect,
            Qt.AlignLeft | Qt.AlignVCenter,
            painter.fontMetrics().elidedText(
                self._title, Qt.ElideRight, int(text_rect.width())
            ),
        )

        if self._badge is not None:
            small = ui_font(11)
            painter.setFont(small)
            painter.setPen(QColor(active.muted))
            badge = str(self._badge)
            width = painter.fontMetrics().horizontalAdvance(badge)
            painter.drawText(
                QRectF(rect.width() - width - 12, 0, width, rect.height()),
                Qt.AlignRight | Qt.AlignVCenter,
                badge,
            )
        painter.end()
