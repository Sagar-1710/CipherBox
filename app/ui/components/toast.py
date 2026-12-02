"""Non-blocking toasts with an animated clipboard timer bar."""

from __future__ import annotations

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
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

from app.ui.components import icons
from app.ui.components.aurora import accent_gradient
from app.ui.theme.colors import palette


class _TimerBar(QWidget):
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

    def set_value(self, value: float) -> None:
        self._set_value(value)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(0, 0, self.width() * self._value, self.height())
        painter.fillRect(rect, accent_gradient(QRectF(self.rect())))
        painter.end()


class Toast(QWidget):
    """A small message that appears at the bottom right of its parent."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self._panel = QFrame()
        self._panel.setObjectName("ToastPanel")
        self._panel.setMinimumWidth(280)
        self._panel.setMaximumWidth(380)
        outer.addWidget(self._panel)

        panel_layout = QVBoxLayout(self._panel)
        panel_layout.setContentsMargins(14, 10, 14, 8)
        panel_layout.setSpacing(6)

        row = QHBoxLayout()
        row.setSpacing(10)
        self._icon = QLabel()
        self._icon.setFixedSize(18, 18)
        row.addWidget(self._icon, alignment=Qt.AlignTop)
        self._text = QLabel()
        self._text.setObjectName("Body")
        self._text.setWordWrap(True)
        row.addWidget(self._text, 1)
        panel_layout.addLayout(row)

        self._bar = _TimerBar()
        self._bar.hide()
        panel_layout.addWidget(self._bar)

        self._effect = QGraphicsOpacityEffect(self)
        self._effect.setOpacity(0.0)
        self.setGraphicsEffect(self._effect)
        self._animation = QPropertyAnimation(self._effect, b"opacity", self)
        self._animation.setDuration(180)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)

        self._bar_animation = QPropertyAnimation(self._bar, b"value", self)
        self._bar_animation.setStartValue(1.0)
        self._bar_animation.setEndValue(0.0)
        self._bar_animation.setEasingCurve(QEasingCurve.Linear)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._fade_out)
        self.hide()

    def show_message(
        self,
        text: str,
        kind: str = "success",
        *,
        duration_ms: int = 3200,
        progress_ms: int | None = None,
    ) -> None:
        active = palette()
        if kind == "success":
            name, color = "check", active.success
        elif kind == "warning":
            name, color = "warning", active.warning
        elif kind == "danger":
            name, color = "warning", active.danger
        else:
            name, color = "info", active.info

        self._icon.setPixmap(icons.pixmap(name, color, 18))
        self._text.setText(text)
        self._bar.setVisible(progress_ms is not None)
        if progress_ms:
            self._bar_animation.stop()
            self._bar._set_value(1.0)
            self._bar_animation.setDuration(progress_ms)
            self._bar_animation.start()

        self.adjustSize()
        self.reposition()
        self.show()
        self.raise_()

        self._animation.stop()
        self._animation.setStartValue(self._effect.opacity())
        self._animation.setEndValue(1.0)
        self._animation.start()

        self._hide_timer.stop()
        self._hide_timer.start(max(duration_ms, progress_ms or 0))

    def _fade_out(self) -> None:
        self._animation.stop()
        self._animation.setStartValue(self._effect.opacity())
        self._animation.setEndValue(0.0)
        self._animation.finished.connect(self._hide_after_fade)

    def _hide_after_fade(self) -> None:
        self._animation.finished.disconnect(self._hide_after_fade)
        if self._effect.opacity() <= 0.01:
            self.hide()

    def reposition(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self.adjustSize()
        x = max(16, parent.width() - self.width() - 24)
        y = max(16, parent.height() - self.height() - 24)
        self.move(x, y)
