"""Password generator panel."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.core.generator import GeneratorOptions, generate_password
from app.services.clipboard import ClipboardService
from app.ui.components.buttons import AppButton
from app.ui.components.dialogs import FramelessDialog
from app.ui.components.elided import ElidedLabel
from app.ui.components.inputs import StrengthLine
from app.ui.components.typography import MonoLabel
from app.ui.theme import mono_font
from app.ui.theme.colors import palette


class GeneratorDialog(FramelessDialog):
    """Generate a strong random password, then copy it or use it."""

    def __init__(self, clipboard: ClipboardService, parent=None) -> None:
        super().__init__(parent, "Password generator", width=440)
        self._clipboard = clipboard
        self._password = ""
        self._suppress = False

        self._display = ElidedLabel("")
        self._display.setFont(mono_font(19))
        self._display.setMinimumHeight(38)
        self.add_widget(self._display)

        actions = QHBoxLayout()
        actions.setSpacing(4)
        self._copy = AppButton("Copy", "link")
        self._copy.clicked.connect(self._copy_password)
        self._refresh = AppButton("Regenerate", "link")
        self._refresh.clicked.connect(self._generate)
        actions.addWidget(self._copy)
        actions.addWidget(self._refresh)
        actions.addStretch(1)
        self.content.addLayout(actions)

        self._meter = StrengthLine()
        self.add_widget(self._meter)

        length_row = QHBoxLayout()
        length_row.setSpacing(12)
        caption = QLabel("Length")
        caption.setObjectName("Muted")
        length_row.addWidget(caption)
        self._slider = QSlider(Qt.Horizontal)
        self._slider.setRange(8, 64)
        self._slider.setValue(20)
        self._slider.valueChanged.connect(self._on_length)
        length_row.addWidget(self._slider, 1)
        self._length_value = MonoLabel("20", 13)
        self._length_value.setMinimumWidth(24)
        self._length_value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        length_row.addWidget(self._length_value)
        self.content.addLayout(length_row)

        options = QVBoxLayout()
        options.setSpacing(6)
        self._uppercase = QCheckBox("Uppercase A-Z")
        self._lowercase = QCheckBox("Lowercase a-z")
        self._digits = QCheckBox("Numbers 0-9")
        self._symbols = QCheckBox("Symbols !@#$")
        self._avoid = QCheckBox("Avoid look-alike characters")
        for option in (
            self._uppercase,
            self._lowercase,
            self._digits,
            self._symbols,
            self._avoid,
        ):
            option.setChecked(not option is self._avoid)
            option.toggled.connect(self._generate)
            options.addWidget(option)
        self.content.addLayout(options)

        self._error = self.error_banner()

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        buttons.addStretch(1)
        cancel = AppButton("Cancel", "ghost")
        cancel.clicked.connect(self.reject)
        self._use = AppButton("Use password", "primary")
        self._use.clicked.connect(self.accept)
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
        self._display.setToolTip("")
        self._meter.set_password(self._password)
        self._error.hide()
        self._copy.setEnabled(True)
        self._use.setEnabled(True)

    def _show_all_classes(self) -> None:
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
        self._copy.setText("Copied")
        QTimer.singleShot(1500, self._restore_copy)

    def _restore_copy(self) -> None:
        self._copy.setText("Copy")

    def refresh_theme(self) -> None:
        self._display.setFont(mono_font(19))
        self._length_value.setStyleSheet(f"color: {palette().text};")
