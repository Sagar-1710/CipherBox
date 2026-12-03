"""Settings dialog: auto-lock, clipboard, theme, backups and password change."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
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
from app.ui.components.cards import Card, Divider
from app.ui.components.dialogs import FramelessDialog
from app.ui.components.inputs import (
    LabeledField,
    PasswordField,
    StrengthMeter,
    ToggleSwitch,
)
from app.ui.settings_store import save_settings


def _setting_row(title: str, description: str, control: QWidget) -> QWidget:
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(16)

    text_column = QVBoxLayout()
    text_column.setSpacing(2)
    title_label = QLabel(title)
    title_label.setStyleSheet("font-weight: 600;")
    text_column.addWidget(title_label)
    description_label = QLabel(description)
    description_label.setObjectName("Caption")
    description_label.setWordWrap(True)
    text_column.addWidget(description_label)
    layout.addLayout(text_column, 1)
    layout.addWidget(control, alignment=Qt.AlignVCenter)
    return row


class ChangeMasterPasswordDialog(FramelessDialog):
    """Re-keys the vault after verifying the current password."""

    def __init__(self, vault: VaultService, parent=None) -> None:
        super().__init__(parent, "Change master password", width=540)
        self._vault = vault

        note = QLabel(
            "Every entry is re-encrypted with the new password. Your two-factor "
            "authentication and recovery codes stay the same."
        )
        note.setObjectName("Muted")
        note.setWordWrap(True)
        self.add_widget(note)

        self.current = PasswordField("Current master password")
        self.add_widget(LabeledField("Current password", self.current))

        self.new = PasswordField("New master password")
        self.add_widget(LabeledField("New password", self.new))

        self.confirm = PasswordField("Repeat new password")
        self.add_widget(LabeledField("Confirm new password", self.confirm))

        self.meter = StrengthMeter()
        self.new.textChanged.connect(self.meter.set_password)
        self.add_widget(self.meter)

        self._error = self.error_banner()

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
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
    """User preferences and maintenance actions."""

    theme_changed = Signal(str)
    settings_changed = Signal()
    export_requested = Signal()
    import_requested = Signal()
    password_changed = Signal()

    def __init__(self, vault: VaultService, settings: VaultSettings, parent=None) -> None:
        super().__init__(
            parent, "Settings", width=640, close_on_outside_click=True
        )
        self._vault = vault
        self._settings = settings

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setFixedHeight(560)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 8, 0)
        body_layout.setSpacing(14)

        # ---------------------------------------------------------- security
        security = Card(margins=(20, 18, 20, 18), spacing=12)
        heading = QLabel("Security")
        heading.setObjectName("Subheading")
        security.add(heading)

        self.auto_lock = QComboBox()
        lock_values = [
            ("1 minute", 1),
            ("5 minutes", 5),
            ("10 minutes", 10),
            ("15 minutes", 15),
            ("30 minutes", 30),
            ("1 hour", 60),
            ("Never", 0),
        ]
        for label, value in lock_values:
            self.auto_lock.addItem(label, value)
        self._select_data(self.auto_lock, settings.auto_lock_minutes)
        self.auto_lock.currentIndexChanged.connect(self._on_auto_lock)
        security.add(
            _setting_row(
                "Auto-lock after inactivity",
                "Clear the key from memory after a period without input.",
                self.auto_lock,
            )
        )
        security.add(Divider())

        self.clipboard_combo = QComboBox()
        for value in (10, 20, 30, 60):
            self.clipboard_combo.addItem(f"{value} seconds", value)
        self._select_data(self.clipboard_combo, settings.clipboard_seconds)
        self.clipboard_combo.currentIndexChanged.connect(self._on_clipboard)
        security.add(
            _setting_row(
                "Clear clipboard",
                "Copied passwords are removed from the clipboard after this delay.",
                self.clipboard_combo,
            )
        )
        security.add(Divider())

        self.lock_minimize = ToggleSwitch(settings.lock_on_minimize)
        self.lock_minimize.toggled.connect(self._on_lock_minimize)
        security.add(
            _setting_row(
                "Lock when minimized",
                "Require both factors again whenever the window is minimized.",
                self.lock_minimize,
            )
        )
        security.add(Divider())

        change_row = QHBoxLayout()
        change_text = QLabel("Master password")
        change_text.setStyleSheet("font-weight: 600;")
        change_row.addWidget(change_text)
        change_row.addStretch(1)
        change_button = AppButton("Change password", "secondary", "key", 16)
        change_button.clicked.connect(self._change_password)
        change_row.addWidget(change_button)
        security.body.addLayout(change_row)

        self._password_status = QLabel("")
        self._password_status.setObjectName("SuccessText")
        self._password_status.hide()
        security.add(self._password_status)
        body_layout.addWidget(security)

        # -------------------------------------------------------- appearance
        appearance = Card(margins=(20, 18, 20, 18), spacing=12)
        appearance_heading = QLabel("Appearance")
        appearance_heading.setObjectName("Subheading")
        appearance.add(appearance_heading)

        self.theme = QComboBox()
        self.theme.addItem("Dark", "dark")
        self.theme.addItem("Light", "light")
        self._select_data(self.theme, settings.theme)
        self.theme.currentIndexChanged.connect(self._on_theme)
        appearance.add(
            _setting_row(
                "Theme",
                "Dark is designed for low light; light suits bright rooms.",
                self.theme,
            )
        )
        body_layout.addWidget(appearance)

        # ------------------------------------------------------------ backup
        backup_card = Card(margins=(20, 18, 20, 18), spacing=12)
        backup_heading = QLabel("Backup")
        backup_heading.setObjectName("Subheading")
        backup_card.add(backup_heading)
        backup_note = QLabel(
            "Backups stay encrypted with your master password and 2FA. Store the "
            "file somewhere safe; importing replaces the current vault."
        )
        backup_note.setObjectName("Caption")
        backup_note.setWordWrap(True)
        backup_card.add(backup_note)

        backup_buttons = QHBoxLayout()
        backup_buttons.setSpacing(10)
        export_button = AppButton("Export encrypted backup", "secondary", "download", 16)
        export_button.clicked.connect(self.export_requested.emit)
        import_button = AppButton("Import backup", "secondary", "upload", 16)
        import_button.clicked.connect(self._request_import)
        backup_buttons.addWidget(export_button)
        backup_buttons.addWidget(import_button)
        backup_buttons.addStretch(1)
        backup_card.body.addLayout(backup_buttons)
        body_layout.addWidget(backup_card)

        # ------------------------------------------------------------- about
        about = Card(margins=(20, 18, 20, 18), spacing=8)
        about_heading = QLabel("About CipherBox")
        about_heading.setObjectName("Subheading")
        about.add(about_heading)
        version = QLabel(f"{APP_NAME} {APP_VERSION}")
        version.setStyleSheet("font-weight: 600;")
        about.add(version)
        algorithms = QLabel(
            "AES-256-GCM for data, Argon2id for key derivation, TOTP for the second "
            "factor. Everything stays on this computer: no cloud, no telemetry."
        )
        algorithms.setObjectName("Caption")
        algorithms.setWordWrap(True)
        about.add(algorithms)
        body_layout.addWidget(about)
        body_layout.addStretch(1)

        scroll.setWidget(body)
        self.add_widget(scroll)

    # --------------------------------------------------------------- helpers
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
            self._password_status.setText(
                "Master password changed. All entries were re-encrypted."
            )
            self._password_status.show()
            self.password_changed.emit()

    def _request_import(self) -> None:
        self.accept()
        self.import_requested.emit()
