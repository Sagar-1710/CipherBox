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
        self.hide()

        self.card = QFrame(self)
        self.card.setObjectName("SidePanel")
        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(26, 22, 26, 22)
        self.body.setSpacing(14)
        self.card.setFixedWidth(width)

        self._effect = QGraphicsOpacityEffect(self.card)
        self._effect.setOpacity(1.0)
        self.card.setGraphicsEffect(self._effect)

        self._slide_animation = QPropertyAnimation(self.card, b"pos", self)
        self._slide_animation.setDuration(duration("panel"))
        self._slide_animation.setEasingCurve(QEasingCurve.OutCubic)

        self._fade_animation = QPropertyAnimation(self._effect, b"opacity", self)
        self._fade_animation.setDuration(duration("panel"))
        self._fade_animation.setEasingCurve(QEasingCurve.OutCubic)

        self._group = QParallelAnimationGroup(self)
        self._group.addAnimation(self._slide_animation)
        self._group.addAnimation(self._fade_animation)
        self._fade_animation.finished.connect(self._after_animation)

        self.setFocusPolicy(Qt.StrongFocus)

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

        self._slide_animation.stop()
        self._slide_animation.setStartValue(self.card.pos())
        self._slide_animation.setEndValue(QPoint(target_x, 0))
        self._fade_animation.stop()
        self._fade_animation.setStartValue(0.0)
        self._fade_animation.setEndValue(1.0)
        self._group.start()

    def close_drawer(self) -> None:
        if self._closing:
            return
        parent = self.parentWidget()
        if parent is None:
            self.hide()
            return
        self._closing = True
        self._slide_animation.stop()
        self._slide_animation.setStartValue(self.card.pos())
        self._slide_animation.setEndValue(QPoint(parent.width(), 0))
        self._fade_animation.stop()
        self._fade_animation.setStartValue(self._effect.opacity())
        self._fade_animation.setEndValue(0.0)
        self._group.start()

    def _after_animation(self) -> None:
        if self._closing:
            self.hide()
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
