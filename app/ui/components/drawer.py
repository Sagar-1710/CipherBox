"""Right-side drawer with a dimmed backdrop and a slide animation."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    Property,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame, QVBoxLayout, QWidget

from app.ui.theme.tokens import MOTION, QR_INK, WINDOW


class Drawer(QWidget):
    """Overlay panel used for the add/edit entry form."""

    closed = Signal()

    def __init__(self, parent: QWidget, width: int = WINDOW["drawer"]) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self._width = width
        self._closing = False
        self.hide()

        self.card = QFrame(self)
        self.card.setObjectName("DrawerCard")
        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(28, 24, 28, 24)
        self.body.setSpacing(16)

        self._animation = QPropertyAnimation(self.card, b"pos", self)
        self._animation.setDuration(MOTION["slow"])
        self._animation.setEasingCurve(QEasingCurve.OutCubic)
        self._animation.finished.connect(self._after_animation)

        self._dim = 0.0
        self._dim_animation = QPropertyAnimation(self, b"dim", self)
        self._dim_animation.setDuration(MOTION["normal"])
        self._group = QParallelAnimationGroup(self)
        self._group.addAnimation(self._animation)
        self._group.addAnimation(self._dim_animation)

        self.setFocusPolicy(Qt.StrongFocus)

    # ------------------------------------------------------------ properties
    def _get_dim(self) -> float:
        return self._dim

    def _set_dim(self, value: float) -> None:
        self._dim = value
        self.update()

    dim = Property(float, _get_dim, _set_dim)

    # ---------------------------------------------------------------- public
    def open(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self._closing = False
        self.setGeometry(parent.rect())
        width = min(self._width, max(320, parent.width() - 80))
        self.card.setFixedWidth(width)
        self.card.setFixedHeight(parent.height())
        self.card.move(parent.width(), 0)
        self.show()
        self.raise_()
        self.setFocus()
        self._dim = 0.0
        self._animation.stop()
        self._animation.setStartValue(self.card.pos())
        self._animation.setEndValue(QPoint(parent.width() - width, 0))
        self._dim_animation.stop()
        self._dim_animation.setStartValue(0.0)
        self._dim_animation.setEndValue(1.0)
        self._group.start()

    def close_drawer(self) -> None:
        if self._closing:
            return
        parent = self.parentWidget()
        if parent is None:
            self.hide()
            return
        self._closing = True
        self._animation.stop()
        self._animation.setStartValue(self.card.pos())
        self._animation.setEndValue(QPoint(parent.width(), 0))
        self._dim_animation.stop()
        self._dim_animation.setStartValue(self._dim)
        self._dim_animation.setEndValue(0.0)
        self._group.start()

    def _after_animation(self) -> None:
        if self._closing:
            self.hide()
            self._closing = False
            self.closed.emit()

    # ---------------------------------------------------------------- events
    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        if self.isVisible():
            self.card.setFixedHeight(self.height())
            self.card.move(self.width() - self.card.width(), 0)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        alpha = int(165 * self._dim)
        shade = QColor(QR_INK)
        shade.setAlpha(alpha)
        painter.fillRect(self.rect(), shade)
        painter.end()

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
