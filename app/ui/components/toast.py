"""Flat bottom-center toasts with auto-dismiss, hover pause and a timer line."""

from __future__ import annotations

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.buttons import IconButton
from app.ui.theme import ui_font
from app.ui.theme.colors import palette
from app.ui.theme.motion import duration

CARD_WIDTH = 420
STACK_LIMIT = 3
TOAST_GAP = 8

# Success/info 3 s, warning 5 s, error 7 s.
DURATIONS = {
    "success": 3000,
    "info": 3000,
    "warning": 5000,
    "danger": 7000,
    "error": 7000,
}


class _TimerLine(QWidget):
    """2 px line that drains while the toast is open."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._value = 1.0
        self.setFixedHeight(2)

    def _get_value(self) -> float:
        return self._value

    def _set_value(self, value: float) -> None:
        self._value = max(0.0, min(1.0, value))
        self.update()

    value = Property(float, _get_value, _set_value)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.fillRect(
            QRectF(0, 0, self.width() * self._value, self.height()),
            QColor(palette().accent),
        )
        painter.end()


class ToastCard(QFrame):
    """One flat toast. Dismisses itself and deletes after the fade."""

    dismissing = Signal(object)
    finished = Signal(object)

    def __init__(
        self,
        text: str,
        kind: str,
        duration_ms: int,
        progress_ms: int | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("ToastPanel")
        self.message = text
        self._kind = kind
        self._duration = duration_ms
        self._remaining = duration_ms
        self._dismissing = False
        self._hovered = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 9, 8, 0)
        layout.setSpacing(7)

        row = QHBoxLayout()
        row.setSpacing(8)
        self._text = QLabel(text)
        self._text.setFont(ui_font(13))
        self._text.setTextFormat(Qt.PlainText)
        self._text.setWordWrap(False)
        row.addWidget(self._text, 1)

        self._close = IconButton(
            "win-close", 12, palette().muted, "Dismiss notification", parent=self
        )
        self._close.setFixedSize(22, 22)
        self._close.clicked.connect(self.dismiss)
        row.addWidget(self._close, alignment=Qt.AlignVCenter)
        layout.addLayout(row)

        self._bar = _TimerLine()
        self._bar.hide()
        layout.addWidget(self._bar)
        self._progress_ms = progress_ms

        self._effect = QGraphicsOpacityEffect(self)
        self._effect.setOpacity(0.0)
        self.setGraphicsEffect(self._effect)

        self._show_animation = QPropertyAnimation(self._effect, b"opacity", self)
        self._show_animation.setDuration(duration("fast"))
        self._show_animation.setEasingCurve(QEasingCurve.OutCubic)

        self._bar_animation = QPropertyAnimation(self._bar, b"value", self)
        self._bar_animation.setStartValue(1.0)
        self._bar_animation.setEndValue(0.0)
        self._bar_animation.setEasingCurve(QEasingCurve.Linear)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)

        self.set_message(text, kind, duration_ms, progress_ms)

    @property
    def progress_visible(self) -> bool:
        return self._bar.isVisible()

    def set_message(
        self,
        text: str,
        kind: str,
        duration_ms: int,
        progress_ms: int | None = None,
    ) -> None:
        self.message = text
        self._kind = kind
        self._duration = duration_ms
        self._remaining = duration_ms
        self._text.setText(text)
        self._progress_ms = progress_ms
        self._bar.setVisible(progress_ms is not None)
        if progress_ms is not None:
            self._bar_animation.stop()
            self._bar._set_value(1.0)
            self._bar_animation.setDuration(progress_ms)
        self._bar_animation.stop()

    def start(self) -> None:
        self.show()
        self._show_animation.stop()
        self._show_animation.setStartValue(self._effect.opacity())
        self._show_animation.setEndValue(1.0)
        self._show_animation.start()

        self._timer.start(self._remaining)
        if self._progress_ms:
            self._bar_animation.start()
        if self._hovered:
            self._pause()

    def _pause(self) -> None:
        if self._dismissing:
            return
        remaining = self._timer.remainingTime()
        if remaining > 0:
            self._remaining = remaining
        self._timer.stop()
        self._bar_animation.pause()

    def _resume(self) -> None:
        if self._dismissing or not self.isVisible():
            return
        if self._remaining > 0:
            self._timer.start(self._remaining)
        if self._progress_ms:
            self._bar_animation.resume()

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hovered = True
        self._pause()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._hovered = False
        self._resume()
        super().leaveEvent(event)

    def dismiss(self) -> None:
        if self._dismissing:
            return
        self._dismissing = True
        self._hovered = False
        self._timer.stop()
        self._bar_animation.stop()
        self.dismissing.emit(self)

        fade = QPropertyAnimation(self._effect, b"opacity", self)
        fade.setDuration(duration("panel"))
        fade.setStartValue(self._effect.opacity())
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.OutCubic)
        fade.finished.connect(self._finish)
        self._group = fade
        fade.start()

    def _finish(self) -> None:
        self.finished.emit(self)
        self.deleteLater()


class Toast(QWidget):
    """Up to three stacked toasts at the bottom center of one parent."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setFixedWidth(CARD_WIDTH)
        self._cards: list[ToastCard] = []
        self._fading: set[ToastCard] = set()
        self.hide()

    @property
    def active_count(self) -> int:
        return len(self._cards)

    def show_message(
        self,
        text: str,
        kind: str = "success",
        *,
        duration_ms: int | None = None,
        progress_ms: int | None = None,
    ) -> None:
        timeout = progress_ms if progress_ms is not None else duration_ms
        if timeout is None:
            timeout = DURATIONS.get(kind, 3000)

        for card in self._cards:
            if card.message == text:
                card.set_message(text, kind, timeout, progress_ms)
                self._relayout()
                card.start()
                self._reveal()
                return

        while len(self._cards) >= STACK_LIMIT:
            oldest = self._cards.pop(0)
            oldest.dismiss()

        card = ToastCard(text, kind, timeout, progress_ms, parent=self)
        card.dismissing.connect(self._remove_card)
        card.finished.connect(self._after_card_finished)
        self._cards.append(card)
        card.show()
        self._relayout()
        self._reveal()
        card.start()

    def _reveal(self) -> None:
        self.show()
        self.raise_()

    def _remove_card(self, card: ToastCard) -> None:
        if card in self._cards:
            self._cards.remove(card)
        self._fading.add(card)
        self._relayout()

    def _after_card_finished(self, card: ToastCard) -> None:
        self._fading.discard(card)
        if not self._cards and not self._fading:
            self.hide()

    def _relayout(self) -> None:
        y = 0
        for card in self._cards:
            card.setFixedWidth(CARD_WIDTH)
            card.layout().activate()
            height = card.layout().heightForWidth(CARD_WIDTH)
            if height <= 0:
                height = card.sizeHint().height()
            card.setFixedHeight(height)
            card.move(0, y)
            y += height + TOAST_GAP
        self.setFixedHeight(max(1, y - TOAST_GAP))
        self.reposition()

    def reposition(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        x = max(16, (parent.width() - self.width()) // 2)
        y = max(16, parent.height() - self.height() - 28)
        self.move(x, y)
