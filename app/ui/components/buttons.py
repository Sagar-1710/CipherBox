"""Button components: gradient primary, secondary, ghost and icon buttons."""

from __future__ import annotations

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QPushButton, QToolButton

from app.ui.components import icons
from app.ui.components.aurora import accent_gradient
from app.ui.theme.colors import palette
from app.ui.theme.tokens import MOTION, RADIUS


class IconButton(QToolButton):
    """A compact, icon-only button with a custom SVG icon."""

    def __init__(
        self,
        name: str,
        size: int = 18,
        color: str | None = None,
        tooltip: str | None = None,
        parent=None,
        object_name: str | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_name = name
        self._icon_size = size
        self._color = color
        self._color_role = self._role_for(color)
        if object_name:
            self.setObjectName(object_name)
        if tooltip:
            self.setToolTip(tooltip)
        self.setCursor(Qt.PointingHandCursor)
        self.setIconSize(QSize(size, size))
        self.setFixedSize(36, 36)
        self.refresh_icon()

    @staticmethod
    def _role_for(color: str | None) -> str | None:
        """Remember which palette role a themed icon colour came from."""
        if color is None:
            return "text_muted"
        active = palette()
        for role in (
            "text",
            "text_muted",
            "text_faint",
            "accent",
            "accent_text",
            "success",
            "warning",
            "danger",
        ):
            if color == getattr(active, role):
                return role
        return None

    def refresh_icon(self) -> None:
        color = (
            getattr(palette(), self._color_role)
            if self._color_role
            else (self._color or palette().text_muted)
        )
        self.setIcon(icons.icon(self._icon_name, color, self._icon_size))

    def set_icon_name(self, name: str) -> None:
        self._icon_name = name
        self.refresh_icon()

    def set_color(self, color: str | None) -> None:
        self._color = color
        self._color_role = self._role_for(color)
        self.refresh_icon()


class AppButton(QPushButton):
    """Text button with a leading icon.

    ``kind="primary"`` is painted as the accent gradient with a soft glow and
    a subtle hover lift; every other kind is styled by the global QSS.
    """

    def __init__(
        self,
        text: str = "",
        kind: str = "secondary",
        icon_name: str | None = None,
        icon_size: int = 18,
        parent=None,
        *,
        height: int | None = None,
    ) -> None:
        super().__init__(text, parent)
        self._icon_name = icon_name
        self._icon_size = icon_size
        self._kind = kind
        self._hover = 0.0
        self._pressed = False
        self.setProperty("kind", kind)
        self.setCursor(Qt.PointingHandCursor)
        if icon_name:
            self.setIconSize(QSize(icon_size, icon_size))
        if kind == "primary":
            self.setMinimumHeight(height or 44)
            self._shadow = QGraphicsDropShadowEffect(self)
            self._shadow.setBlurRadius(28)
            self._shadow.setOffset(0, 6)
            self._set_glow(False)
        self._animation = QPropertyAnimation(self, b"hoverAmount", self)
        self._animation.setDuration(MOTION["fast"])
        self._animation.setEasingCurve(QEasingCurve.OutCubic)
        self.refresh_icon()

    # ----------------------------------------------------------- properties
    def _get_hover(self) -> float:
        return self._hover

    def _set_hover(self, value: float) -> None:
        self._hover = value
        if self._kind == "primary":
            self._set_glow(value > 0.5)
        self.update()

    hoverAmount = Property(float, _get_hover, _set_hover)

    def _set_glow(self, strong: bool) -> None:
        color = QColor(palette().glow)
        color.setAlpha(120 if strong else 80)
        self._shadow.setColor(color)
        self._shadow.setBlurRadius(34 if strong else 24)

    @property
    def kind(self) -> str:
        return self._kind

    def set_kind(self, kind: str) -> None:
        self._kind = kind
        self.setProperty("kind", kind)
        self.style().unpolish(self)
        self.style().polish(self)
        self.refresh_icon()
        self.update()

    def refresh_icon(self) -> None:
        if not self._icon_name:
            return
        if self._kind == "primary":
            color = palette().text_on_accent
        elif self._kind in ("danger", "dangerSolid"):
            color = palette().text_on_accent if self._kind == "dangerSolid" else palette().danger
        elif self._kind in ("ghost", "link"):
            color = palette().text_muted
        else:
            color = palette().text
        self.setIcon(icons.icon(self._icon_name, color, self._icon_size))

    # --------------------------------------------------------------- events
    def enterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._animate_hover(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._animate_hover(0.0)
        super().leaveEvent(event)

    def _animate_hover(self, target: float) -> None:
        self._animation.stop()
        self._animation.setStartValue(self._hover)
        self._animation.setEndValue(target)
        self._animation.start()

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._pressed = True
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    # -------------------------------------------------------------- painting
    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if self._kind != "primary":
            super().paintEvent(event)
            return

        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        inset = 1.0 if self._pressed else 0.0
        rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        path = QPainterPath()
        path.addRoundedRect(rect, RADIUS["button"], RADIUS["button"])

        if self.isEnabled():
            if active.name == "light":
                # Slightly deeper than the fill tokens so white labels keep AA.
                fill = QLinearGradient(rect.topLeft(), rect.bottomRight())
                fill.setColorAt(0.0, QColor(active.accent).darker(118))
                fill.setColorAt(1.0, QColor(active.accent_2).darker(125))
            else:
                fill = accent_gradient(rect, active)
            if self._hover > 0.0:
                highlight = QColor("#FFFFFF")
                highlight.setAlpha(int(18 * self._hover))
                painter.fillPath(path, fill)
                painter.fillPath(path, highlight)
            else:
                painter.fillPath(path, fill)
        else:
            painter.fillPath(path, QColor(active.accent_soft))

        if self.hasFocus():
            focus = QColor(active.text_on_accent)
            focus.setAlpha(180)
            painter.setPen(QPen(focus, 1.5))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(
                QRectF(self.rect()).adjusted(2.5, 2.5, -2.5, -2.5),
                RADIUS["button"] - 2,
                RADIUS["button"] - 2,
            )

        text_color = QColor(active.text_on_accent) if self.isEnabled() else QColor(active.text_muted)
        font = QFont(self.font())
        font.setWeight(QFont.DemiBold)
        font.setPixelSize(13)
        painter.setFont(font)

        icon = self.icon()
        has_icon = not icon.isNull() and not self.text()
        if not icon.isNull():
            icon_size = self._icon_size
            total_icon = icon_size + (8 if self.text() else 0)
            text_width = painter.fontMetrics().horizontalAdvance(self.text())
            content_width = total_icon + text_width
            x = rect.center().x() - content_width / 2
            y = rect.center().y() - icon_size / 2
            icon.paint(painter, QRectF(x, y, icon_size, icon_size).toRect())
            if self.text():
                painter.setPen(text_color)
                painter.drawText(
                    QRectF(x + total_icon, rect.top(), text_width + 2, rect.height()),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    self.text(),
                )
        else:
            painter.setPen(text_color)
            painter.drawText(rect, Qt.AlignCenter, self.text())
        painter.end()
