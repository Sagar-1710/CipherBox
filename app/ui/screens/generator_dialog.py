"""Password generator dialog."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.core.generator import GeneratorOptions, generate_password
from app.services.clipboard import ClipboardService
from app.ui.components.buttons import AppButton, IconButton
from app.ui.components.dialogs import FramelessDialog
from app.ui.components.inputs import StrengthMeter, ToggleSwitch
from app.ui.theme.colors import palette


class _ToggleRow(QWidget):
    def __init__(self, label: str, checked: bool = True, parent=None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        text = QLabel(label)
        text.setObjectName("Caption")
        row.addWidget(text, 1)
        self.switch = ToggleSwitch(checked)
        row.addWidget(self.switch)

    def isChecked(self) -> bool:  # noqa: N802 - Qt naming
        return self.switch.isChecked()

    def setChecked(self, value: bool) -> None:  # noqa: N802 - Qt naming
        self.switch.setChecked(value)

    @property
    def toggled(self):
        return self.switch.toggled


class GeneratorDialog(FramelessDialog):
    """Generate a strong random password and either copy or use it."""

    def __init__(self, clipboard: ClipboardService, parent=None) -> None:
        super().__init__(parent, "Password generator", width=540)
        self._clipboard = clipboard
        self._password = ""
        self._suppress = False

        display_row = QHBoxLayout()
        display_row.setSpacing(10)
        display_card = QWidget()
        display_card.setObjectName("Card")
        display_card.setStyleSheet(
            f"QWidget#Card {{ background: {palette().card}; "
            f"border: 1px solid {palette().border_strong}; border-radius: 14px; }}"
        )
        display_layout = QHBoxLayout(display_card)
        display_layout.setContentsMargins(16, 10, 12, 10)
        self._display = QLineEdit()
        self._display.setReadOnly(True)
        self._display.setFrame(False)
        self._display.setMinimumHeight(46)
        self._display.setStyleSheet(
            "background: transparent; border: none; padding: 0;"
        )
        mono = QFont(["Cascadia Mono", "Consolas", "Courier New"])
        mono.setPixelSize(18)
        self._display.setFont(mono)
        display_layout.addWidget(self._display, 1)

        self._copy = IconButton("copy", 18, palette().text_muted, "Copy password")
        self._copy.setFixedSize(38, 38)
        self._copy.clicked.connect(self._copy_password)
        display_layout.addWidget(self._copy)

        self._refresh = IconButton("refresh", 18, palette().text_muted, "Generate again")
        self._refresh.setFixedSize(38, 38)
        self._refresh.clicked.connect(self._generate)
        display_layout.addWidget(self._refresh)
        display_row.addWidget(display_card)
        self.content.addLayout(display_row)

        self._meter = StrengthMeter()
        self.add_widget(self._meter)

        length_row = QHBoxLayout()
        length_row.setSpacing(12)
        length_label = QLabel("Length")
        length_label.setObjectName("Muted")
        length_row.addWidget(length_label)
        self._slider = QSlider(Qt.Horizontal)
        self._slider.setRange(8, 64)
        self._slider.setValue(20)
        self._slider.valueChanged.connect(self._on_length)
        length_row.addWidget(self._slider, 1)
        self._length_value = QLabel("20")
        self._length_value.setObjectName("CountPill")
        self._length_value.setMinimumWidth(34)
        self._length_value.setAlignment(Qt.AlignCenter)
        length_row.addWidget(self._length_value)
        self.content.addLayout(length_row)

        options = QGridLayout()
        options.setHorizontalSpacing(24)
        options.setVerticalSpacing(4)
        self._uppercase = _ToggleRow("Uppercase A-Z")
        self._lowercase = _ToggleRow("Lowercase a-z")
        self._digits = _ToggleRow("Numbers 0-9")
        self._symbols = _ToggleRow("Symbols !@#$")
        self._avoid = _ToggleRow("Avoid look-alike characters", False)
        for option in (
            self._uppercase,
            self._lowercase,
            self._digits,
            self._symbols,
            self._avoid,
        ):
            option.toggled.connect(self._generate)
        options.addWidget(self._uppercase, 0, 0)
        options.addWidget(self._lowercase, 0, 1)
        options.addWidget(self._digits, 1, 0)
        options.addWidget(self._symbols, 1, 1)
        options.addWidget(self._avoid, 2, 0, 1, 2)
        self.content.addLayout(options)

        self._error = self.error_banner()

        note = QLabel(
            "Generated locally with Python's secrets module. CipherBox never sends "
            "passwords anywhere."
        )
        note.setObjectName("Faint")
        note.setWordWrap(True)
        self.add_widget(note)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        cancel = AppButton("Cancel", "ghost")
        cancel.clicked.connect(self.reject)
        self._use = AppButton("Use password", "primary")
        self._use.clicked.connect(self.accept)
        buttons.addStretch(1)
        buttons.addWidget(cancel)
        buttons.addWidget(self._use)
        self.content.addLayout(buttons)

        self._generate()

    def password(self) -> str:
        return self._password

    def _options(self) -> GeneratorOptions:
        return GeneratorOptions(
            length=self._slider.value(),
            lowercase=self._lowercase.isChecked(),
            uppercase=self._uppercase.isChecked(),
            digits=self._digits.isChecked(),
            symbols=self._symbols.isChecked(),
            avoid_ambiguous=self._avoid.isChecked(),
        )

    def _on_length(self, value: int) -> None:
        self._length_value.setText(str(value))
        self._generate()

    def _generate(self) -> None:
        if self._suppress:
            return
        try:
            self._password = generate_password(self._options())
        except ValueError:
            self._show_all_classes()
            self._password = generate_password(self._options())
        self._display.setText(self._password)
        self._meter.set_password(self._password)
        self._error.hide()
        self._copy.setEnabled(True)
        self._use.setEnabled(True)

    def _show_all_classes(self) -> None:
        """Re-check options if the user unchecked everything."""
        self._suppress = True
        if not any(
            option.isChecked()
            for option in (self._uppercase, self._lowercase, self._digits, self._symbols)
        ):
            self._lowercase.setChecked(True)
            self._digits.setChecked(True)
        self._suppress = False

    def _copy_password(self) -> None:
        if not self._password:
            return
        self._clipboard.copy_secret(self._password)
        self._copy.set_icon_name("check")
        self._copy.set_color(palette().success)
        QTimer.singleShot(1400, self._restore_copy)

    def _restore_copy(self) -> None:
        self._copy.set_icon_name("copy")
        self._copy.set_color(palette().text_muted)
