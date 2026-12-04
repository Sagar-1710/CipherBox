"""Right-side form panel with a hairline edge and a short slide."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    Qt,
    Signal,
)
from PySide6.QtWidgets import QFrame, QGraphicsOpacityEffect, QVBoxLayout, QWidget

from app.ui.theme.motion import duration, slide
from app.ui.theme.tokens import WINDOW


class Drawer(QWidget):
    """Overlay that hosts the add/edit form at the right edge."""

    closed = Signal()

    def __init__(self, parent: QWidget, width: int = WINDOW["drawer"]) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self._width = width
        self._closing = False
        self._group: QParallelAnimationGroup | None = None
        self.hide()

        self.card = QFrame(self)
        self.card.setObjectName("SidePanel")
        # QFrame needs this for the stylesheet background to fill the panel.
        self.card.setAttribute(Qt.WA_StyledBackground, True)
        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(26, 22, 26, 22)
        self.body.setSpacing(14)
        self.card.setFixedWidth(width)

        self._effect = QGraphicsOpacityEffect(self.card)
        self._effect.setOpacity(1.0)
        self.card.setGraphicsEffect(self._effect)

        self.setFocusPolicy(Qt.StrongFocus)

    def _animate(self, target_x: int, target_opacity: float, hide_after: bool) -> None:
        """Run a fresh slide and fade; reused groups never restart reliably."""
        length = duration("panel")
        group = QParallelAnimationGroup(self)

        slide_animation = QPropertyAnimation(self.card, b"pos", group)
        slide_animation.setDuration(length)
        slide_animation.setEasingCurve(QEasingCurve.OutCubic)
        slide_animation.setStartValue(self.card.pos())
        slide_animation.setEndValue(QPoint(target_x, 0))
        group.addAnimation(slide_animation)

        fade = QPropertyAnimation(self._effect, b"opacity", group)
        fade.setDuration(length)
        fade.setEasingCurve(QEasingCurve.OutCubic)
        fade.setStartValue(self._effect.opacity())
        fade.setEndValue(target_opacity)
        group.addAnimation(fade)

        if hide_after:
            group.finished.connect(self._after_close)
        else:
            group.finished.connect(self._clear_group)
        self._group = group
        group.start()

    def _clear_group(self) -> None:
        self._group = None

    def open(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self._closing = False
        self.setGeometry(parent.rect())
        width = min(self._width, max(320, parent.width() - 80))
        self.card.setFixedWidth(width)
        self.card.setFixedHeight(parent.height())
        target_x = parent.width() - width
        self.card.move(target_x + slide(), 0)
        self._effect.setOpacity(0.0)
        self.show()
        self.raise_()
        self.setFocus()
        self._animate(target_x, 1.0, hide_after=False)

    def close_drawer(self) -> None:
        if self._closing:
            return
        parent = self.parentWidget()
        if parent is None:
            self.hide()
            return
        if self._group is not None:
            self._group.stop()
            self._group = None
        self._closing = True
        self._animate(parent.width(), 0.0, hide_after=True)

    def _after_close(self) -> None:
        self._group = None
        self.hide()
        self._effect.setOpacity(1.0)
        self._closing = False
        self.closed.emit()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        if self.isVisible():
            self.card.setFixedHeight(self.height())
            self.card.move(self.width() - self.card.width(), 0)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if not self.card.geometry().contains(event.position().toPoint()):
            self.close_drawer()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.key() == Qt.Key_Escape:
            self.close_drawer()
            event.accept()
            return
        super().keyPressEvent(event)
