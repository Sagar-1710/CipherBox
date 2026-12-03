"""Settings: one column of hairline-separated rows."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app import APP_NAME, APP_VERSION
from app.core.vault import InvalidPasswordError, VaultService
from app.db.models import VaultSettings
from app.ui.components.buttons import AppButton
from app.ui.components.dialogs import FramelessDialog
from app.ui.components.inputs import (
    LabeledField,
    PasswordField,
    StrengthLine,
    ToggleSwitch,
)
from app.ui.components.typography import CapsLabel, SerifLabel
from app.ui.settings_store import save_settings
from app.ui.theme import ui_font
from app.ui.theme.colors import palette


def _setting_row(title: str, description: str, control: QWidget) -> QFrame:
    row = QFrame()
    row.setObjectName("FieldRow")
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 11, 0, 12)
    layout.setSpacing(24)

    text_column = QVBoxLayout()
    text_column.setSpacing(2)
    title_label = QLabel(title)
    title_label.setFont(ui_font(13))
    text_column.addWidget(title_label)
    description_label = QLabel(description)
    description_label.setObjectName("Secondary")
    description_label.setWordWrap(True)
    text_column.addWidget(description_label)
    layout.addLayout(text_column, 1)
    layout.addWidget(control, alignment=Qt.AlignVCenter)
    return row


class ChangeMasterPasswordDialog(FramelessDialog):
    """Re-keys the vault after verifying the current password."""

    def __init__(self, vault: VaultService, parent=None) -> None:
        super().__init__(parent, "Change master password", width=460)
        self._vault = vault

        note = QLabel(
            "Every entry is encrypted again with the new password. Two-factor "
            "authentication and recovery codes do not change."
        )
        note.setObjectName("Secondary")
        note.setWordWrap(True)
        self.add_widget(note)

        self.current = PasswordField("Current master password")
        self.add_widget(LabeledField("Current password", self.current))

        self.new = PasswordField("New master password")
        self.add_widget(LabeledField("New password", self.new))

        self.confirm = PasswordField("Repeat new password")
        self.add_widget(LabeledField("Confirm new password", self.confirm))

        self.meter = StrengthLine()
        self.new.textChanged.connect(self.meter.set_password)
        self.add_widget(self.meter)

        self._error = self.error_banner()

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        cancel = AppButton("Cancel", "ghost")
        cancel.clicked.connect(self.reject)
        self._save = AppButton("Change password", "primary")
        self._save.clicked.connect(self._change)
        buttons.addStretch(1)
        buttons.addWidget(cancel)
        buttons.addWidget(self._save)
        self.content.addLayout(buttons)

        self.current.setFocus()

    def _show_error(self, message: str) -> None:
        self._error.setText(message)
        self._error.show()

    def _change(self) -> None:
        current = self.current.text()
        new = self.new.text()
        if len(new) < 8:
            self._show_error("Use at least 8 characters for the new master password.")
            return
        if new != self.confirm.text():
            self._show_error("The new passwords do not match.")
            return
        self._error.hide()
        self._save.setEnabled(False)
        self._save.setText("Re-encrypting vault...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        QApplication.processEvents()
        try:
            self._vault.change_master_password(current, new)
        except InvalidPasswordError:
            self._show_error("The current master password is incorrect.")
            return
        except Exception as exc:
            self._show_error(f"Could not change the password: {exc}")
            return
        finally:
            QApplication.restoreOverrideCursor()
            self._save.setEnabled(True)
            self._save.setText("Change password")

        self.accept()


class SettingsDialog(FramelessDialog):
    """Preferences and maintenance actions in a single column."""

    theme_changed = Signal(str)
    settings_changed = Signal()
    export_requested = Signal()
    import_requested = Signal()
    password_changed = Signal()

    def __init__(self, vault: VaultService, settings: VaultSettings, parent=None) -> None:
        super().__init__(parent, "Settings", width=640, close_on_outside_click=True)
        self._vault = vault
        self._settings = settings

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setFixedHeight(540)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 12, 0)
        body_layout.setSpacing(0)

        # ---------------------------------------------------------- security
        body_layout.addWidget(self._section("Security"))

        self.auto_lock = QComboBox()
        for label, value in (
            ("1 minute", 1),
            ("5 minutes", 5),
            ("10 minutes", 10),
            ("15 minutes", 15),
            ("30 minutes", 30),
            ("1 hour", 60),
            ("Never", 0),
        ):
            self.auto_lock.addItem(label, value)
        self._select_data(self.auto_lock, settings.auto_lock_minutes)
        self.auto_lock.currentIndexChanged.connect(self._on_auto_lock)
        body_layout.addWidget(
            _setting_row(
                "Auto-lock",
                "Clear the key from memory after this long without input.",
                self.auto_lock,
            )
        )

        self.clipboard_combo = QComboBox()
        for value in (10, 20, 30, 60):
            self.clipboard_combo.addItem(f"{value} seconds", value)
        self._select_data(self.clipboard_combo, settings.clipboard_seconds)
        self.clipboard_combo.currentIndexChanged.connect(self._on_clipboard)
        body_layout.addWidget(
            _setting_row(
                "Clear clipboard",
                "Copied passwords leave the clipboard after this delay.",
                self.clipboard_combo,
            )
        )

        self.lock_minimize = ToggleSwitch(settings.lock_on_minimize)
        self.lock_minimize.toggled.connect(self._on_lock_minimize)
        body_layout.addWidget(
            _setting_row(
                "Lock when minimized",
                "Ask for both factors again when the window is minimized.",
                self.lock_minimize,
            )
        )

        change_button = AppButton("Change password", "secondary")
        change_button.clicked.connect(self._change_password)
        body_layout.addWidget(
            _setting_row(
                "Master password",
                "Re-encrypt the vault with a new master password.",
                change_button,
            )
        )

        self._password_status = QLabel("")
        self._password_status.setObjectName("SuccessText")
        self._password_status.hide()
        body_layout.addWidget(self._password_status)

        # -------------------------------------------------------- appearance
        body_layout.addSpacing(22)
        body_layout.addWidget(self._section("Appearance"))

        self.theme = QComboBox()
        self.theme.addItem("System", "system")
        self.theme.addItem("Light", "light")
        self.theme.addItem("Dark", "dark")
        self._select_data(self.theme, settings.theme)
        self.theme.currentIndexChanged.connect(self._on_theme)
        body_layout.addWidget(
            _setting_row(
                "Theme",
                "Paper for bright rooms, Ink for low light.",
                self.theme,
            )
        )

        # ------------------------------------------------------------ backup
        body_layout.addSpacing(22)
        body_layout.addWidget(self._section("Backup"))

        backup_row = QWidget()
        backup_layout = QHBoxLayout(backup_row)
        backup_layout.setContentsMargins(0, 0, 0, 0)
        backup_layout.setSpacing(8)
        export_button = AppButton("Export", "secondary")
        export_button.clicked.connect(self.export_requested.emit)
        import_button = AppButton("Import", "secondary")
        import_button.clicked.connect(self._request_import)
        backup_layout.addWidget(export_button)
        backup_layout.addWidget(import_button)
        backup_layout.addStretch(1)
        body_layout.addWidget(
            _setting_row(
                "Encrypted backup",
                "Backups stay encrypted. Importing replaces the current vault.",
                backup_row,
            )
        )

        # ------------------------------------------------------------- about
        body_layout.addSpacing(22)
        body_layout.addWidget(self._section("About"))

        about = QWidget()
        about_layout = QVBoxLayout(about)
        about_layout.setContentsMargins(0, 10, 0, 0)
        about_layout.setSpacing(4)
        version = QLabel(f"{APP_NAME} {APP_VERSION}")
        version.setFont(ui_font(13))
        about_layout.addWidget(version)
        algorithms = QLabel(
            "AES-256-GCM, Argon2id, TOTP. Everything stays on this computer."
        )
        algorithms.setObjectName("Secondary")
        algorithms.setWordWrap(True)
        about_layout.addWidget(algorithms)
        body_layout.addWidget(about)
        body_layout.addStretch(1)

        scroll.setWidget(body)
        self.add_widget(scroll)

    # --------------------------------------------------------------- helpers
    @staticmethod
    def _section(title: str) -> QLabel:
        label = CapsLabel(title)
        label.setContentsMargins(0, 0, 0, 2)
        return label

    @staticmethod
    def _select_data(combo: QComboBox, value: int | str) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _persist(self) -> None:
        save_settings(self._vault.db, self._settings)
        self.settings_changed.emit()

    def _on_auto_lock(self) -> None:
        self._settings.auto_lock_minutes = int(self.auto_lock.currentData())
        self._persist()

    def _on_clipboard(self) -> None:
        self._settings.clipboard_seconds = int(self.clipboard_combo.currentData())
        self._persist()

    def _on_lock_minimize(self, checked: bool) -> None:
        self._settings.lock_on_minimize = checked
        self._persist()

    def _on_theme(self) -> None:
        name = str(self.theme.currentData())
        self._settings.theme = name
        save_settings(self._vault.db, self._settings)
        self.theme_changed.emit(name)

    def _change_password(self) -> None:
        dialog = ChangeMasterPasswordDialog(self._vault, self)
        if dialog.exec() == QDialog.Accepted:
            self._password_status.setText("Master password changed. Entries re-encrypted.")
            self._password_status.show()
            self.password_changed.emit()

    def _request_import(self) -> None:
        self.accept()
        self.import_requested.emit()
