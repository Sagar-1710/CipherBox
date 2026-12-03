"""Fields, search, code boxes, strength line and the settings switch."""

from __future__ import annotations

import re
from typing import Callable

from PySide6.QtCore import (
    QEvent,
    QEasingCurve,
    QPropertyAnimation,
    Property,
    QRectF,
    QRegularExpression,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QPainter,
    QRegularExpressionValidator,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.core.generator import strength_for
from app.ui.components import icons
from app.ui.components.typography import CapsLabel
from app.ui.theme import mono_font, ui_font
from app.ui.theme.colors import palette
from app.ui.theme.tokens import RADIUS


class LabeledField(QWidget):
    """Caption above an input, with an optional error line below."""

    def __init__(self, label: str, field: QWidget | None = None, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.label = CapsLabel(label)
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


class FieldRow(QFrame):
    """A hairline-separated document row: caption, value, hover actions."""

    def __init__(
        self,
        caption: str,
        value: QWidget | None = None,
        parent=None,
        *,
        spacing: int = 4,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("FieldRow")
        self._actions: list[QPushButton] = []
        self._value = value

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 9, 0, 13)
        layout.setSpacing(spacing)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)
        self.caption = CapsLabel(caption)
        header.addWidget(self.caption)
        header.addStretch(1)

        self._action_bar = QWidget(self)
        action_layout = QHBoxLayout(self._action_bar)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(2)
        self._action_layout = action_layout
        self._action_bar.hide()
        header.addWidget(self._action_bar)
        layout.addLayout(header)

        if value is not None:
            layout.addWidget(value)

        self.setFocusPolicy(Qt.NoFocus)
        if value is not None:
            value.installEventFilter(self)

    def add_action(
        self,
        text: str,
        callback: Callable[[], None],
        tooltip: str = "",
    ) -> QPushButton:
        button = QPushButton(text)
        button.setProperty("kind", "link")
        button.setCursor(Qt.PointingHandCursor)
        button.setFocusPolicy(Qt.TabFocus)
        button.setFixedHeight(20)
        if tooltip:
            button.setToolTip(tooltip)
        button.clicked.connect(callback)
        self._action_layout.addWidget(button)
        self._actions.append(button)
        return button

    def actions_visible(self) -> bool:
        return self._action_bar.isVisible()

    def _show_actions(self, visible: bool) -> None:
        if not self._actions:
            return
        self._action_bar.setVisible(visible)

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._show_actions(True)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if not self.focusWithin():
            self._show_actions(False)
        super().leaveEvent(event)

    def focusWithin(self) -> bool:
        from PySide6.QtWidgets import QApplication

        widget = QApplication.focusWidget()
        if widget is None:
            return False
        return widget is self or self.isAncestorOf(widget)

    def eventFilter(self, obj, event):  # noqa: N802 - Qt naming
        if event.type() == QEvent.FocusIn:
            self._show_actions(True)
        elif event.type() == QEvent.FocusOut:
            from PySide6.QtCore import QTimer

            QTimer.singleShot(0, lambda: self._show_actions(self.focusWithin()))
        return super().eventFilter(obj, event)


class PasswordField(QLineEdit):
    """Password input with a show/hide eye action."""

    def __init__(self, placeholder: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setEchoMode(QLineEdit.Password)
        self.setMinimumHeight(38)
        self._visible = False
        self._extra_actions: list[tuple[object, str]] = []
        self._action = self.addAction(
            icons.icon("eye", palette().muted, 18), QLineEdit.TrailingPosition
        )
        self._action.setToolTip("Show password")
        self._action.triggered.connect(self.toggle_visibility)

    def add_trailing_action(self, name: str, tooltip: str, callback) -> None:
        action = self.addAction(
            icons.icon(name, palette().muted, 18), QLineEdit.TrailingPosition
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
        self._action.setIcon(icons.icon(name, palette().muted, 18))
        for action, extra_name in self._extra_actions:
            action.setIcon(icons.icon(extra_name, palette().muted, 18))

    def refresh_theme(self) -> None:
        self.refresh_icon()


class SearchField(QLineEdit):
    """Bottom-hairline search field with a Ctrl+F hint on the right."""

    def __init__(self, placeholder: str = "Search entries", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("SearchField")
        self.setPlaceholderText(placeholder)
        self.setClearButtonEnabled(False)
        self.setMinimumHeight(36)
        self._search_action = self.addAction(
            icons.icon("search", palette().muted, 16), QLineEdit.LeadingPosition
        )
        self._clear_action = self.addAction(
            icons.icon("win-close", palette().muted, 12), QLineEdit.TrailingPosition
        )
        self._clear_action.setToolTip("Clear search")
        self._clear_action.setVisible(False)
        self._clear_action.triggered.connect(self.clear)
        self.textChanged.connect(self._sync_clear_action)

        self._hint = QLabel("Ctrl+F", self)
        self._hint.setFont(ui_font(11))
        self._hint.setStyleSheet(f"color: {palette().muted};")
        self._hint.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._hint.adjustSize()

    def _sync_clear_action(self, text: str) -> None:
        self._clear_action.setVisible(bool(text))
        self._hint.setVisible(not text)

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        self._hint.adjustSize()
        self._hint.move(
            max(8, self.width() - self._hint.width() - 4),
            (self.height() - self._hint.height()) // 2,
        )

    def refresh_icon(self) -> None:
        self._search_action.setIcon(icons.icon("search", palette().muted, 16))
        self._clear_action.setIcon(icons.icon("win-close", palette().muted, 12))
        self._hint.setStyleSheet(f"color: {palette().muted};")

    def refresh_theme(self) -> None:
        self.refresh_icon()


SearchInput = SearchField


class _OtpDigit(QLineEdit):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("OtpDigit")
        self.setAlignment(Qt.AlignCenter)
        self.setMaxLength(1)
        self.setFixedSize(44, 52)
        self.setValidator(QRegularExpressionValidator(QRegularExpression(r"[0-9]")))
        self.setAttribute(Qt.WA_MacShowFocusRect, False)


class OtpInput(QWidget):
    """Six square code boxes with auto-advance, backspace and paste."""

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


class StrengthLine(QWidget):
    """A single 3 px strength line with a quiet label underneath."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._score = -1
        self._label = ""
        self._entropy = 0.0
        self.setFixedHeight(24)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_password(self, password: str) -> None:
        if not password:
            self._score = -1
            self._label = ""
            self._entropy = 0.0
        else:
            score, label, entropy = strength_for(password)
            self._score = score
            self._label = label
            self._entropy = entropy
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        from app.ui.theme.tokens import STRENGTH_ROLES

        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(active.hairline))
        painter.drawRect(QRectF(0, 0, self.width(), 3))
        if self._score >= 0:
            role = STRENGTH_ROLES[min(self._score, len(STRENGTH_ROLES) - 1)]
            share = (self._score + 1) / 5
            painter.setBrush(QColor(getattr(active, role)))
            painter.drawRect(QRectF(0, 0, self.width() * share, 3))

        if self._label:
            painter.setFont(ui_font(11))
            painter.setPen(QColor(active.muted))
            text = f"{self._label}, {round(self._entropy)} bits"
            painter.drawText(
                QRectF(0, 6, self.width(), 16),
                Qt.AlignLeft | Qt.AlignVCenter,
                text,
            )
        painter.end()


# Backwards-compatible name for the old segmented meter.
StrengthMeter = StrengthLine


class PasswordChecklist(QWidget):
    """Master password requirements, ticked as they are met."""

    CHECKS = (
        ("At least 8 characters", lambda p: len(p) >= 8),
        (
            "Upper and lower case",
            lambda p: any(c.isupper() for c in p) and any(c.islower() for c in p),
        ),
        ("At least one number", lambda p: any(c.isdigit() for c in p)),
        ("At least one symbol", lambda p: any(not c.isalnum() for c in p)),
    )

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self._icons: list[QLabel] = []
        self._labels: list[QLabel] = []
        for text, _check in self.CHECKS:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(7)
            icon = QLabel()
            icon.setFixedSize(14, 14)
            row_layout.addWidget(icon)
            label = QLabel(text)
            label.setFont(ui_font(12))
            row_layout.addWidget(label)
            row_layout.addStretch(1)
            layout.addWidget(row)
            self._icons.append(icon)
            self._labels.append(label)
        self.set_password("")

    def set_password(self, password: str) -> None:
        active = palette()
        for icon, label, (_text, check) in zip(self._icons, self._labels, self.CHECKS):
            met = check(password)
            color = active.success if met else active.muted
            icon.setPixmap(icons.pixmap("check" if met else "minus", color, 12))
            label.setStyleSheet(f"color: {active.text if met else active.secondary};")


class ToggleSwitch(QAbstractButton):
    """Small flat switch used in settings."""

    def __init__(self, checked: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(38, 22)
        self._position = 1.0 if checked else 0.0
        self._animation = QPropertyAnimation(self, b"position", self)
        self._animation.setDuration(120)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)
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

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        return QSize(38, 22)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        track = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        if self.isChecked():
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(active.accent))
        else:
            painter.setPen(QColor(active.hairline_strong))
            painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)

        diameter = 14.0
        left = 4.0 + self._position * (self.width() - diameter - 8.0)
        knob = QRectF(left, 4.0, diameter, diameter)
        painter.setPen(Qt.NoPen)
        painter.setBrush(
            QColor(active.on_accent if self.isChecked() else active.muted)
        )
        painter.drawEllipse(knob)
        painter.end()

    def refresh_theme(self) -> None:
        self.update()


def field_gap() -> int:
    """The 8 px hairline radius used by inputs."""
    return RADIUS["input"]
