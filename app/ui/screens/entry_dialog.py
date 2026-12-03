"""Add and edit entry form hosted in the right-side panel."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.core.vault import VaultService
from app.db.models import Entry
from app.services.clipboard import ClipboardService
from app.ui.components.buttons import AppButton, IconButton
from app.ui.components.inputs import LabeledField, PasswordField, StrengthLine
from app.ui.components.typography import CapsLabel, SerifLabel
from app.ui.theme.colors import palette
from app.ui.screens.generator_dialog import GeneratorDialog

DEFAULT_CATEGORIES = ["Social", "Banking", "Work", "Shopping", "Email", "Other"]


class EntryForm(QWidget):
    """The side-panel contents for creating or updating a vault entry."""

    saved = Signal(int)
    cancelled = Signal()

    def __init__(
        self,
        vault: VaultService,
        clipboard: ClipboardService,
        entry: Entry | None = None,
        default_category: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._vault = vault
        self._clipboard = clipboard
        self._entry = entry
        self.result_entry_id: int | None = entry.id if entry else None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        header = QHBoxLayout()
        header.setSpacing(8)
        title = SerifLabel("Edit entry" if entry else "New entry", 24)
        header.addWidget(title, 1)
        close = IconButton("win-close", 15, palette().muted, "Close")
        close.setFixedSize(28, 28)
        close.clicked.connect(self.cancelled.emit)
        header.addWidget(close)
        layout.addLayout(header)

        self.site = QLineEdit(entry.site if entry else "")
        self.site.setPlaceholderText("GitHub")
        self.site.setMinimumHeight(38)
        layout.addWidget(LabeledField("Site or app", self.site))

        self.username = QLineEdit(entry.username if entry else "")
        self.username.setPlaceholderText("name@example.com")
        self.username.setMinimumHeight(38)
        layout.addWidget(LabeledField("Username or email", self.username))

        password_header = QHBoxLayout()
        password_header.setSpacing(6)
        password_header.addWidget(CapsLabel("Password"))
        password_header.addStretch(1)
        generate = AppButton("Generate", "link")
        generate.clicked.connect(self._open_generator)
        password_header.addWidget(generate)
        layout.addLayout(password_header)

        self.password = PasswordField("Password")
        self.password.setMinimumHeight(38)
        if entry:
            self.password.setText(entry.password)
        layout.addWidget(self.password)

        self.meter = StrengthLine()
        self.meter.set_password(entry.password if entry else "")
        self.password.textChanged.connect(self.meter.set_password)
        layout.addWidget(self.meter)

        self.url = QLineEdit(entry.url if entry else "")
        self.url.setPlaceholderText("https://example.com")
        self.url.setMinimumHeight(38)
        layout.addWidget(LabeledField("Website", self.url))

        category_row = QHBoxLayout()
        category_row.setSpacing(12)
        self.category = QComboBox()
        self.category.setEditable(True)
        self.category.setMinimumHeight(38)
        categories = sorted(set(DEFAULT_CATEGORIES) | set(vault.categories()) | {"General"})
        self.category.addItems(categories)
        preferred = entry.category if entry else (default_category or "General")
        index = self.category.findText(preferred)
        if index >= 0:
            self.category.setCurrentIndex(index)
        else:
            self.category.setCurrentText(preferred)
        category_row.addWidget(LabeledField("Category", self.category), 1)

        self.favorite = QCheckBox("Favorite")
        self.favorite.setChecked(bool(entry and entry.favorite))
        category_row.addWidget(self.favorite, alignment=Qt.AlignBottom)
        layout.addLayout(category_row)

        self.notes = QTextEdit(entry.notes if entry else "")
        self.notes.setPlaceholderText("Notes, recovery answers, anything else.")
        self.notes.setFixedHeight(84)
        layout.addWidget(LabeledField("Notes", self.notes))

        self.totp_secret = QLineEdit(entry.totp_secret if entry else "")
        self.totp_secret.setPlaceholderText("Base32 secret")
        self.totp_secret.setMinimumHeight(38)
        layout.addWidget(LabeledField("One-time password secret", self.totp_secret))

        layout.addStretch(1)

        self.error = QLabel("")
        self.error.setObjectName("ErrorBanner")
        self.error.setWordWrap(True)
        self.error.hide()
        layout.addWidget(self.error)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        cancel = AppButton("Cancel", "ghost")
        cancel.clicked.connect(self.cancelled.emit)
        self.save = AppButton("Save" if entry else "Add entry", "primary")
        self.save.clicked.connect(self._save_entry)
        actions.addStretch(1)
        actions.addWidget(cancel)
        actions.addWidget(self.save)
        layout.addLayout(actions)

        self.save.setDefault(True)
        self.site.setFocus()

    def _open_generator(self) -> None:
        dialog = GeneratorDialog(self._clipboard, self.window())
        if dialog.exec() == QDialog.Accepted and dialog.password():
            self.password.setText(dialog.password())
            self.password.setFocus()

    def _show_error(self, message: str) -> None:
        self.error.setText(message)
        self.error.show()

    def _save_entry(self) -> None:
        site = self.site.text().strip()
        if not site:
            self._show_error("A site or app name is required.")
            self.site.setFocus()
            return
        category = self.category.currentText().strip() or "General"
        url = self.url.text().strip()
        if url and not url.casefold().startswith(("http://", "https://")):
            url = f"https://{url}"
        totp_secret = "".join(self.totp_secret.text().split()).upper()

        try:
            if self._entry is None:
                created = self._vault.add_entry(
                    site=site,
                    username=self.username.text(),
                    password=self.password.text(),
                    notes=self.notes.toPlainText(),
                    category=category,
                    favorite=self.favorite.isChecked(),
                    url=url,
                    totp_secret=totp_secret,
                )
                self.result_entry_id = created.id
            else:
                self._entry.site = site
                self._entry.username = self.username.text()
                self._entry.password = self.password.text()
                self._entry.url = url
                self._entry.notes = self.notes.toPlainText()
                self._entry.totp_secret = totp_secret
                self._entry.category = category
                self._entry.favorite = self.favorite.isChecked()
                self._vault.update_entry(self._entry)
                self.result_entry_id = self._entry.id
        except Exception as exc:
            self._show_error(f"Could not save the entry: {exc}")
            return

        self.saved.emit(self.result_entry_id or 0)
