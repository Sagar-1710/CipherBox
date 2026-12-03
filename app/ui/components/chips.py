"""Pills and filter chips."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from app.ui.components.aurora import draw_gradient_border
from app.ui.theme.colors import palette


class FilterChip(QPushButton):
    """Pill-shaped filter toggle used above the entry list."""

    def __init__(self, text: str, parent=None) -> None:
        super().__init__(text, parent)
        self.setProperty("kind", "filter")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)


class FilterPillLabel(QPushButton):
    """Pill chip whose label elides instead of being cropped by its width."""

    def __init__(self, text: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self._full_text = text
        self.setProperty("kind", "filter")
        self.setCursor(Qt.PointingHandCursor)

    def set_full_text(self, text: str) -> None:
        self._full_text = text or ""
        self._apply_elide()

    def full_text(self) -> str:
        return self._full_text

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        self._apply_elide()

    def _apply_elide(self) -> None:
        width = max(0, self.width() - 26)
        elided = self.fontMetrics().elidedText(self._full_text, Qt.ElideRight, width)
        super().setText(elided)


class CountPill(QLabel):
    def __init__(self, text: str = "", parent=None) -> None:
        super().__init__(text, parent)
        self.setObjectName("CountPill")


class CategoryChip(QLabel):
    """Category label with a coloured dot."""

    def __init__(self, text: str = "", dot_color: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Chip")
        self._dot = dot_color or palette().accent
        self.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 2, 10, 2)
        row.setSpacing(6)
        self._dot_label = QLabel()
        self._dot_label.setFixedSize(7, 7)
        self._dot_label.setStyleSheet(
            f"background: {self._dot}; border-radius: 3px;"
        )
        row.addWidget(self._dot_label)
        self._text = QLabel(text)
        self._text.setStyleSheet("font-size: 12px;")
        row.addWidget(self._text)

    def setText(self, text: str) -> None:  # noqa: N802 - Qt naming
        self._text.setText(text)
