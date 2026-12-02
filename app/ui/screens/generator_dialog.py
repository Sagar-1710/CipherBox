"""Password generator dialog."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSlider,
)

from app.core.generator import GeneratorOptions, generate_password
from app.services.clipboard import ClipboardService
from app.ui.components.buttons import AppButton, IconButton
from app.ui.components.dialogs import FramelessDialog
from app.ui.components.inputs import StrengthMeter
from app.ui.theme.colors import palette


class GeneratorDialog(FramelessDialog):
    """Generate a strong random password and either copy or use it."""

    def __init__(self, clipboard: ClipboardService, parent=None) -> None:
        super().__init__(parent, "Password generator", width=560)
        self._clipboard = clipboard
        self._password = ""
        self._suppress = False

        label = QLabel("GENERATED PASSWORD")
        label.setObjectName("FieldLabel")
        self.add_widget(label)

        display_row = QHBoxLayout()
        display_row.setSpacing(8)
        self._display = QLineEdit()
        self._display.setReadOnly(True)
        self._display.setMinimumHeight(48)
        mono = QFont(["Cascadia Mono", "Consolas", "Courier New"])
        mono.setPixelSize(16)
        self._display.setFont(mono)
        display_row.addWidget(self._display, 1)

        self._copy = IconButton("copy", 18, palette().text_muted, "Copy password")
        self._copy.setFixedSize(42, 42)
        self._copy.clicked.connect(self._copy_password)
        display_row.addWidget(self._copy)

        self._refresh = IconButton("refresh", 18, palette().text_muted, "Generate again")
        self._refresh.setFixedSize(42, 42)
        self._refresh.clicked.connect(self._generate)
        display_row.addWidget(self._refresh)
        self.content.addLayout(display_row)

        self._meter = StrengthMeter()
        self.add_widget(self._meter)

        length_row = QHBoxLayout()
        length_row.setSpacing(12)
        length_label = QLabel("Length")
        length_label.setObjectName("Muted")
        length_row.addWidget(length_label)
        self._length_value = QLabel("20")
        self._length_value.setStyleSheet("font-weight: 600;")
        self._slider = QSlider(Qt.Horizontal)
        self._slider.setRange(8, 64)
        self._slider.setValue(20)
        self._slider.valueChanged.connect(self._on_length)
        length_row.addWidget(self._slider, 1)
        length_row.addWidget(self._length_value)
        self.content.addLayout(length_row)

        options = QGridLayout()
        options.setHorizontalSpacing(18)
        options.setVerticalSpacing(8)
        self._uppercase = QCheckBox("Uppercase A-Z")
        self._lowercase = QCheckBox("Lowercase a-z")
        self._digits = QCheckBox("Numbers 0-9")
        self._symbols = QCheckBox("Symbols !@#$")
        self._avoid = QCheckBox("Avoid look-alike characters (Il1O0o)")
        for box in (self._uppercase, self._lowercase, self._digits, self._symbols):
            box.setChecked(True)
            box.toggled.connect(self._generate)
        self._avoid.toggled.connect(self._generate)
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
            box.isChecked()
            for box in (self._uppercase, self._lowercase, self._digits, self._symbols)
        ):
            self._lowercase.setChecked(True)
            self._digits.setChecked(True)
        self._suppress = False

    def _copy_password(self) -> None:
        if not self._password:
            return
        self._clipboard.copy_secret(self._password)
        self._copy.set_icon_name("check")
        QTimer.singleShot(1400, lambda: self._copy.set_icon_name("copy"))
