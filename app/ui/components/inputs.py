"""Input widgets used by the setup, unlock and vault screens."""

from __future__ import annotations

import re

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QEvent,
    QPointF,
    QPropertyAnimation,
    QRegularExpression,
    QRectF,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QRegularExpressionValidator,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.core.generator import strength_for
from app.ui.components import icons
from app.ui.theme.colors import palette
from app.ui.theme.tokens import STRENGTH_COLORS


class LabeledField(QWidget):
    """A small caption above an input, with an optional error line."""

    def __init__(self, label: str, field: QWidget | None = None, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.label = QLabel(label.upper())
        self.label.setObjectName("FieldLabel")
        layout.addWidget(self.label)

        if field is not None:
            layout.addWidget(field)
        self._field = field
        self.error = QLabel("")
        self.error.setObjectName("DangerText")
        self.error.setWordWrap(True)
        self.error.hide()
        layout.addWidget(self.error)

    def set_error(self, message: str | None) -> None:
        if message:
            self.error.setText(message)
            self.error.show()
        else:
            self.error.clear()
            self.error.hide()


class PasswordField(QLineEdit):
    """Password input with a show/hide eye action."""

    def __init__(self, placeholder: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setEchoMode(QLineEdit.Password)
        self.setMinimumHeight(44)
        self._visible = False
        self._extra_actions: list[tuple[object, str]] = []
        self._action = self.addAction(
            icons.icon("eye", palette().text_muted, 18), QLineEdit.TrailingPosition
        )
        self._action.setToolTip("Show password")
        self._action.triggered.connect(self.toggle_visibility)

    def add_trailing_action(self, name: str, tooltip: str, callback) -> None:
        """Add another icon inside the field, e.g. the generate action."""
        action = self.addAction(
            icons.icon(name, palette().text_muted, 18), QLineEdit.TrailingPosition
        )
        action.setToolTip(tooltip)
        action.triggered.connect(callback)
        self._extra_actions.append((action, name))

    def toggle_visibility(self) -> None:
        self._visible = not self._visible
        self.setEchoMode(QLineEdit.Normal if self._visible else QLineEdit.Password)
        self._action.setToolTip("Hide password" if self._visible else "Show password")
        self.refresh_icon()

    def refresh_icon(self) -> None:
        name = "eye-off" if self._visible else "eye"
        self._action.setIcon(icons.icon(name, palette().text_muted, 18))
        for action, extra_name in self._extra_actions:
            action.setIcon(icons.icon(extra_name, palette().text_muted, 18))


class SearchField(QLineEdit):
    """Search input with a leading magnifier, clear action and Ctrl+F hint."""

    def __init__(self, placeholder: str = "Search entries", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("SearchField")
        self.setPlaceholderText(placeholder)
        self.setClearButtonEnabled(False)
        self.setMinimumHeight(44)
        self._search_action = self.addAction(
            icons.icon("search", palette().text_muted, 18), QLineEdit.LeadingPosition
        )
        self._clear_action = self.addAction(
            icons.icon("win-close", palette().text_muted, 14), QLineEdit.TrailingPosition
        )
        self._clear_action.setToolTip("Clear search")
        self._clear_action.setVisible(False)
        self._clear_action.triggered.connect(self.clear)
        self.textChanged.connect(self._sync_clear_action)

        self._hint = QLabel("Ctrl+F", self)
        self._hint.setObjectName("KeyCap")
        self._hint.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._hint.adjustSize()

    def _sync_clear_action(self, text: str) -> None:
        self._clear_action.setVisible(bool(text))

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        self._hint.adjustSize()
        self._hint.move(
            max(8, self.width() - self._hint.width() - 42),
            (self.height() - self._hint.height()) // 2,
        )

    def refresh_icon(self) -> None:
        self._search_action.setIcon(icons.icon("search", palette().text_muted, 18))
        self._clear_action.setIcon(icons.icon("win-close", palette().text_muted, 14))


SearchInput = SearchField


class _OtpDigit(QLineEdit):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("OtpDigit")
        self.setAlignment(Qt.AlignCenter)
        self.setMaxLength(1)
        self.setFixedSize(46, 54)
        self.setValidator(QRegularExpressionValidator(QRegularExpression(r"[0-9]")))
        self.setAttribute(Qt.WA_MacShowFocusRect, False)


class OtpInput(QWidget):
    """Six digit boxes with auto-advance, backspace navigation and paste."""

    completed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignLeft)
        self._digits: list[_OtpDigit] = []
        for index in range(6):
            digit = _OtpDigit(self)
            digit.installEventFilter(self)
            digit.textChanged.connect(lambda text, i=index: self._on_text(i, text))
            layout.addWidget(digit)
            self._digits.append(digit)

    def code(self) -> str:
        return "".join(digit.text() for digit in self._digits)

    def clear(self) -> None:
        for digit in self._digits:
            digit.blockSignals(True)
            digit.clear()
            digit.blockSignals(False)
        self._digits[0].setFocus()

    def setFocus(self) -> None:  # noqa: N802 - Qt naming
        for digit in self._digits:
            if not digit.text():
                digit.setFocus()
                return
        self._digits[-1].setFocus()

    def setEnabled(self, enabled: bool) -> None:  # noqa: N802 - Qt naming
        super().setEnabled(enabled)
        for digit in self._digits:
            digit.setEnabled(enabled)

    def _on_text(self, index: int, text: str) -> None:
        digits = re.sub(r"\D", "", text)
        if len(digits) > 1:
            self._fill_from(index, digits)
            return
        if digits and index < len(self._digits) - 1:
            self._digits[index + 1].setFocus()
        if len(self.code()) == 6:
            self.completed.emit()

    def _fill_from(self, index: int, digits: str) -> None:
        for offset, char in enumerate(digits[: 6 - index]):
            self._digits[index + offset].setText(char)
        self._digits[min(index + len(digits), 5)].setFocus()
        if len(self.code()) == 6:
            self.completed.emit()

    def eventFilter(self, obj, event):  # noqa: N802 - Qt naming
        if obj in self._digits and event.type() == QEvent.KeyPress:
            index = self._digits.index(obj)
            if event.key() == Qt.Key_Backspace and not obj.text():
                if index > 0:
                    self._digits[index - 1].setFocus()
                    self._digits[index - 1].clear()
                return True
            if event.key() == Qt.Key_Left and index > 0:
                self._digits[index - 1].setFocus()
                return True
            if event.key() == Qt.Key_Right and index < 5:
                self._digits[index + 1].setFocus()
                return True
            is_paste = (
                event.key() == Qt.Key_V and event.modifiers() & Qt.ControlModifier
            ) or (event.key() == Qt.Key_Insert and event.modifiers() & Qt.ShiftModifier)
            if is_paste:
                text = QGuiApplication.clipboard().text()
                digits = re.sub(r"\D", "", text)
                if digits:
                    self._fill_from(0, digits)
                return True
        return super().eventFilter(obj, event)


class StrengthMeter(QWidget):
    """Five-segment strength meter with a label and entropy caption."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._score = -1
        self._label = "Password strength"
        self._entropy = 0.0
        self.setFixedHeight(44)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_password(self, password: str) -> None:
        if not password:
            self._score = -1
            self._label = "Password strength"
            self._entropy = 0.0
        else:
            score, label, entropy = strength_for(password)
            self._score = score
            self._label = label
            self._entropy = entropy
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        width = self.width()
        gap = 6
        segment = max(1.0, (width - gap * 4) / 5)
        # Weak, fair, good and excellent segments from the design tokens.
        palette_colors = [
            STRENGTH_COLORS[0],
            STRENGTH_COLORS[0],
            STRENGTH_COLORS[1],
            STRENGTH_COLORS[2],
            STRENGTH_COLORS[3],
        ]
        filled = self._score + 1 if self._score >= 0 else 0
        for index in range(5):
            color = (
                QColor(palette_colors[min(self._score, 4)])
                if index < filled
                else QColor(active.border_strong)
            )
            rect = QRectF(index * (segment + gap), 6, segment, 5)
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(rect, 2.5, 2.5)

        font = QFont(self.font())
        font.setPixelSize(12)
        painter.setFont(font)
        painter.setPen(QColor(active.text_muted))
        painter.drawText(0, 31, self._label)
        if self._entropy > 0:
            caption = f"{self._entropy:.0f} bits"
            painter.drawText(
                QRectF(0, 18, width, 20), Qt.AlignRight | Qt.AlignVCenter, caption
            )
        painter.end()


class PasswordChecklist(QWidget):
    """Master password requirements that tick off as they are met."""

    CHECKS = (
        ("At least 8 characters", lambda p: len(p) >= 8),
        ("Upper and lower case", lambda p: any(c.isupper() for c in p) and any(c.islower() for c in p)),
        ("At least one number", lambda p: any(c.isdigit() for c in p)),
        ("At least one symbol", lambda p: any(not c.isalnum() for c in p)),
    )

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self._icons: list[QLabel] = []
        self._labels: list[QLabel] = []
        for text, _check in self.CHECKS:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            icon = QLabel()
            icon.setFixedSize(16, 16)
            row_layout.addWidget(icon)
            label = QLabel(text)
            label.setObjectName("Caption")
            row_layout.addWidget(label)
            row_layout.addStretch(1)
            layout.addWidget(row)
            self._icons.append(icon)
            self._labels.append(label)

    def set_password(self, password: str) -> None:
        active = palette()
        for icon, label, (_text, check) in zip(self._icons, self._labels, self.CHECKS):
            met = check(password)
            name = "check" if met else "minus"
            color = active.success if met else active.text_faint
            icon.setPixmap(icons.pixmap(name, color, 14))
            label.setStyleSheet(
                f"color: {active.text if met else active.text_muted};"
            )


class ToggleSwitch(QAbstractButton):
    """Animated pill switch used for settings."""

    def __init__(self, checked: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(44, 24)
        self._position = 1.0 if checked else 0.0
        self._animation = QPropertyAnimation(self, b"position", self)
        self._animation.setDuration(150)
        self._animation.setEasingCurve(QEasingCurve.InOutCubic)
        self.toggled.connect(self._animate)

    def _get_position(self) -> float:
        return self._position

    def _set_position(self, value: float) -> None:
        self._position = value
        self.update()

    position = Property(float, _get_position, _set_position)

    def _animate(self, checked: bool) -> None:
        self._animation.stop()
        self._animation.setStartValue(self._position)
        self._animation.setEndValue(1.0 if checked else 0.0)
        self._animation.start()

    def sizeHint(self):  # noqa: N802 - Qt naming
        return self.minimumSize()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        track = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        if self.isChecked():
            gradient = QLinearGradient(track.topLeft(), track.topRight())
            gradient.setColorAt(0.0, QColor(active.accent))
            gradient.setColorAt(1.0, QColor(active.accent_2))
            painter.setPen(Qt.NoPen)
            painter.setBrush(gradient)
        else:
            painter.setPen(QColor(active.border_strong))
            painter.setBrush(QColor(active.card))
        painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)

        diameter = 18.0
        left = 3.0 + self._position * (self.width() - diameter - 6.0)
        knob = QRectF(left, 3.0, diameter, diameter)
        painter.setPen(Qt.NoPen)
        painter.setBrush(
            QColor(active.text_on_accent if self.isChecked() else active.text_muted)
        )
        painter.drawEllipse(knob)
        painter.end()
