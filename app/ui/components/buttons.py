"""Flat buttons: primary, secondary, text and icon-only."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFocusEvent
from PySide6.QtWidgets import QPushButton, QToolButton

from app.ui.components import icons
from app.ui.theme.colors import palette


class IconButton(QToolButton):
    """Icon-only button that recolours with the theme."""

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
        self.setFocusPolicy(Qt.TabFocus)
        self.setIconSize(QSize(size, size))
        self.setFixedSize(30, 30)
        self.refresh_icon()

    @staticmethod
    def _role_for(color: str | None) -> str | None:
        if color is None:
            return "muted"
        active = palette()
        for role in (
            "text",
            "secondary",
            "muted",
            "accent",
            "accent_hover",
            "success",
            "warning",
            "danger",
            "on_accent",
        ):
            if color == getattr(active, role):
                return role
        return None

    def refresh_icon(self) -> None:
        color = (
            getattr(palette(), self._color_role)
            if self._color_role
            else (self._color or palette().muted)
        )
        self.setIcon(icons.icon(self._icon_name, color, self._icon_size))

    def refresh_theme(self) -> None:
        self.refresh_icon()

    def set_icon_name(self, name: str) -> None:
        self._icon_name = name
        self.refresh_icon()

    def set_color(self, color: str | None) -> None:
        self._color = color
        self._color_role = self._role_for(color)
        self.refresh_icon()

    def focusInEvent(self, event: QFocusEvent) -> None:  # noqa: N802 - Qt naming
        self.setProperty("kb", event.reason() == Qt.TabFocusReason)
        self.style().unpolish(self)
        self.style().polish(self)
        super().focusInEvent(event)


class AppButton(QPushButton):
    """Text button with an optional leading icon.

    ``kind`` selects the flat style in the stylesheet: primary (solid clay),
    secondary (strong border), ghost, link, danger or dangerSolid.
    """

    def __init__(
        self,
        text: str = "",
        kind: str = "secondary",
        icon_name: str | None = None,
        icon_size: int = 16,
        parent=None,
        *,
        height: int | None = None,
    ) -> None:
        super().__init__(text, parent)
        self._icon_name = icon_name
        self._icon_size = icon_size
        self._kind = kind
        self.setProperty("kind", kind)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        if icon_name:
            self.setIconSize(QSize(icon_size, icon_size))
        self.setMinimumHeight(height or (36 if kind == "primary" else 34))
        self.refresh_icon()

    @property
    def kind(self) -> str:
        return self._kind

    def set_kind(self, kind: str) -> None:
        self._kind = kind
        self.setProperty("kind", kind)
        self.style().unpolish(self)
        self.style().polish(self)
        self.refresh_icon()

    def refresh_icon(self) -> None:
        if not self._icon_name:
            return
        if self._kind == "primary":
            color = palette().on_accent
        elif self._kind in ("danger", "dangerSolid"):
            color = palette().on_accent if self._kind == "dangerSolid" else palette().danger
        elif self._kind in ("ghost", "link"):
            color = palette().accent if self._kind == "link" else palette().secondary
        else:
            color = palette().text
        self.setIcon(icons.icon(self._icon_name, color, self._icon_size))

    def refresh_theme(self) -> None:
        self.refresh_icon()

    def focusInEvent(self, event: QFocusEvent) -> None:  # noqa: N802 - Qt naming
        self.setProperty("kb", event.reason() == Qt.TabFocusReason)
        self.style().unpolish(self)
        self.style().polish(self)
        super().focusInEvent(event)
