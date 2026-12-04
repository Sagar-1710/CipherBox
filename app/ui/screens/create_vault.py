"""Vault creation with a solid clay panel, and the 2FA setup screens."""

from __future__ import annotations

from pathlib import Path

import qrcode
from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.core import totp
from app.core.vault import MIN_MASTER_PASSWORD_LENGTH, VaultCreation, VaultService
from app.services.clipboard import ClipboardService
from app.ui.components import icons
from app.ui.components.buttons import AppButton
from app.ui.components.inputs import (
    LabeledField,
    OtpInput,
    PasswordChecklist,
    PasswordField,
    StrengthLine,
)
from app.ui.components.typography import CapsLabel, SerifLabel
from app.ui.components.wordmark import Wordmark
from app.ui.theme import ui_font
from app.ui.theme.colors import palette
from app.ui.theme.tokens import QR_INK


def _centered_column(parent: QWidget, width: int = 560) -> tuple[QVBoxLayout, QVBoxLayout]:
    """Return (outer layout, column layout) for a centered page."""
    outer = QVBoxLayout(parent)
    outer.setContentsMargins(40, 32, 40, 32)
    outer.setSpacing(0)
    outer.addStretch(1)

    row = QHBoxLayout()
    row.addStretch(1)
    column_widget = QWidget()
    column_widget.setFixedWidth(width)
    column = QVBoxLayout(column_widget)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(14)
    row.addWidget(column_widget)
    row.addStretch(1)
    outer.addLayout(row)
    outer.addStretch(1)
    return outer, column


class BrandPanel(QWidget):
    """Solid clay column with the wordmark and three plain lines."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumWidth(300)
        self.setAttribute(Qt.WA_StyledBackground, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 44, 40, 40)
        layout.setSpacing(0)
        layout.addStretch(1)

        self._mark = QLabel()
        self._mark.setPixmap(icons.mark_pixmap(palette().on_accent, 38))
        layout.addWidget(self._mark)
        layout.addSpacing(14)

        self._wordmark = Wordmark(27, color=palette().on_accent)
        layout.addWidget(self._wordmark)
        layout.addSpacing(30)

        for line in (
            "Encrypted on this device",
            "Two-factor protected",
            "No cloud",
        ):
            label = QLabel(line)
            label.setFont(ui_font(13))
            label.setStyleSheet(f"color: {palette().on_accent};")
            layout.addWidget(label)
            layout.addSpacing(10)

        layout.addStretch(1)
        self.refresh_theme()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(palette().accent))
        painter.end()

    def refresh_theme(self) -> None:
        self._mark.setPixmap(icons.mark_pixmap(palette().on_accent, 38))
        self._wordmark.set_color(palette().on_accent)
        self.update()


class CreateVaultScreen(QWidget):
    """First run: choose the master password."""

    vault_created = Signal(object)

    def __init__(self, vault: VaultService, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._vault = vault

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self._brand = BrandPanel()
        root.addWidget(self._brand, 45)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        holder = QWidget()
        holder_layout = QVBoxLayout(holder)
        holder_layout.setContentsMargins(48, 36, 48, 36)
        holder_layout.setSpacing(0)
        row = QHBoxLayout()
        row.addStretch(1)
        column = QWidget()
        column.setMaximumWidth(400)
        form = QVBoxLayout(column)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(14)
        form.setAlignment(Qt.AlignTop)
        row.addWidget(column)
        row.addStretch(1)
        holder_layout.addStretch(1)
        holder_layout.addLayout(row)
        holder_layout.addStretch(1)
        scroll.setWidget(holder)
        right_layout.addWidget(scroll, 1)
        root.addWidget(right, 55)

        title = SerifLabel("Create your vault", 30)
        form.addWidget(title)

        subtitle = QLabel(
            "One master password encrypts everything. It is never stored."
        )
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)
        form.addWidget(subtitle)
        form.addSpacing(6)

        self.password = PasswordField("Master password")
        self.password.setMinimumHeight(40)
        self.password_field = LabeledField("Master password", self.password)
        form.addWidget(self.password_field)

        self.confirm = PasswordField("Repeat master password")
        self.confirm.setMinimumHeight(40)
        self.confirm_field = LabeledField("Confirm master password", self.confirm)
        form.addWidget(self.confirm_field)

        self.meter = StrengthLine()
        form.addWidget(self.meter)

        self.checklist = PasswordChecklist()
        form.addWidget(self.checklist)

        hint = QLabel(
            f"At least {MIN_MASTER_PASSWORD_LENGTH} characters. Three or four words "
            "are easier to remember and harder to guess."
        )
        hint.setObjectName("Faint")
        hint.setWordWrap(True)
        form.addWidget(hint)

        self.error = QLabel("")
        self.error.setObjectName("ErrorBanner")
        self.error.setWordWrap(True)
        self.error.hide()
        form.addWidget(self.error)

        self.create_button = AppButton("Create vault", "primary")
        self.create_button.setMinimumHeight(38)
        self.create_button.clicked.connect(self._create)
        form.addWidget(self.create_button)

        footnote = QLabel("The master password cannot be recovered.")
        footnote.setObjectName("Faint")
        footnote.setAlignment(Qt.AlignCenter)
        form.addWidget(footnote)

        self.password.textChanged.connect(self._on_password_changed)
        self.confirm.returnPressed.connect(self._create)
        self.password.returnPressed.connect(self.confirm.setFocus)

    def refresh_theme(self) -> None:
        self._brand.refresh_theme()

    def _on_password_changed(self, text: str) -> None:
        self.meter.set_password(text)
        self.checklist.set_password(text)
        self.error.hide()

    def reset(self) -> None:
        self.password.clear()
        self.confirm.clear()
        self.meter.set_password("")
        self.checklist.set_password("")
        self.error.hide()
        self.password.setFocus()

    def _show_error(self, message: str) -> None:
        self.error.setText(message)
        self.error.show()

    def _create(self) -> None:
        password = self.password.text()
        confirm = self.confirm.text()
        if len(password) < MIN_MASTER_PASSWORD_LENGTH:
            self._show_error(
                f"Use at least {MIN_MASTER_PASSWORD_LENGTH} characters for your master password."
            )
            return
        if password != confirm:
            self._show_error("The two passwords do not match.")
            return

        self.error.hide()
        self.create_button.setEnabled(False)
        self.create_button.setText("Creating vault...")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        QApplication.processEvents()
        try:
            creation = self._vault.create_vault(password)
        except Exception as exc:  # surfaced safely, never logs the password
            self._show_error(f"Could not create the vault: {exc}")
            return
        finally:
            QApplication.restoreOverrideCursor()
            self.create_button.setEnabled(True)
            self.create_button.setText("Create vault")

        self.password.clear()
        self.confirm.clear()
        self.vault_created.emit(creation)


class Stepper(QWidget):
    """Text-only four step indicator: 1 Password, 2 Scan, 3 Verify, 4 Recovery."""

    STEPS = ("Password", "Scan", "Verify", "Recovery")

    def __init__(self, current: int = 0, parent=None) -> None:
        super().__init__(parent)
        self._current = current
        self.setFixedHeight(22)
        self.setMinimumWidth(360)

    def set_current(self, index: int) -> None:
        self._current = index
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        return QSize(520, 22)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        font = ui_font(11, QFont.Medium)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 0.8)
        painter.setFont(font)
        x = 0.0
        metrics = painter.fontMetrics()
        for index, step in enumerate(self.STEPS):
            text = f"{index + 1} {step.upper()}"
            width = metrics.horizontalAdvance(text)
            if index == self._current:
                color = active.accent
            elif index < self._current:
                color = active.secondary
            else:
                color = active.muted
            painter.setPen(QColor(color))
            painter.drawText(QRectF(x, 0, width + 2, self.height()), Qt.AlignLeft | Qt.AlignVCenter, text)
            x += width
            if index < len(self.STEPS) - 1:
                painter.setPen(QColor(active.hairline_strong))
                gap_start = x + 12
                painter.drawText(
                    QRectF(gap_start, 0, 24, self.height()),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    "/",
                )
                x = gap_start + 26
        painter.end()


class TotpSetupScreen(QWidget):
    """Step 1: scan the QR code. Step 2: save recovery codes."""

    finished = Signal()

    def __init__(self, vault: VaultService, clipboard: ClipboardService, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._vault = vault
        self._clipboard = clipboard
        self._creation: VaultCreation | None = None

        _, column = _centered_column(self, 620)
        column.setSpacing(10)

        self.logo = QLabel()
        self.logo.setPixmap(icons.logo_pixmap(28))
        column.addWidget(self.logo, alignment=Qt.AlignLeft)
        column.addSpacing(6)

        self.stepper = Stepper(1)
        column.addWidget(self.stepper)
        column.addSpacing(10)

        self.stack = QStackedWidget()
        column.addWidget(self.stack)
        self.stack.addWidget(self._build_scan_step())
        self.stack.addWidget(self._build_recovery_step())
        self.stack.currentChanged.connect(self._sync_step)
        self._sync_step(0)

    def _sync_step(self, index: int) -> None:
        self.stepper.set_current(3 if index == 1 else 1)

    # ------------------------------------------------------------ step one
    def _build_scan_step(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        layout.addWidget(SerifLabel("Scan this code", 26))

        subtitle = QLabel(
            "Use any authenticator app: Microsoft Authenticator, Google "
            "Authenticator, 1Password."
        )
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)
        layout.addSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(28)

        self.qr_label = QLabel()
        self.qr_label.setObjectName("QrTile")
        self.qr_label.setFixedSize(216, 216)
        self.qr_label.setAlignment(Qt.AlignCenter)
        row.addWidget(self.qr_label, alignment=Qt.AlignTop)

        right = QVBoxLayout()
        right.setSpacing(7)
        right.addWidget(CapsLabel("Setup key"))

        self.secret_label = QLabel("")
        self.secret_label.setObjectName("OtpSecret")
        self.secret_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.secret_label.setWordWrap(True)
        right.addWidget(self.secret_label)

        copy_secret = AppButton("Copy setup key", "link")
        copy_secret.clicked.connect(self._copy_secret)
        right.addWidget(copy_secret, alignment=Qt.AlignLeft)
        right.addSpacing(10)

        right.addWidget(CapsLabel("Verification code"))
        self.otp = OtpInput()
        right.addWidget(self.otp)
        self.otp.completed.connect(self._verify)

        self.scan_error = QLabel("")
        self.scan_error.setObjectName("DangerText")
        self.scan_error.setWordWrap(True)
        self.scan_error.hide()
        right.addWidget(self.scan_error)
        right.addSpacing(4)

        self.verify_button = AppButton("Verify", "primary")
        self.verify_button.setMinimumHeight(38)
        self.verify_button.clicked.connect(self._verify)
        right.addWidget(self.verify_button)
        right.addStretch(1)

        row.addLayout(right, 1)
        layout.addLayout(row)

        note = QLabel(
            "CipherBox works offline. The setup key is encrypted inside the vault."
        )
        note.setObjectName("Faint")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)
        return page

    # ------------------------------------------------------------ step two
    def _build_recovery_step(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        layout.addWidget(SerifLabel("Save your recovery codes", 26))

        subtitle = QLabel(
            "Each code unlocks the vault once. They are shown only this time."
        )
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)
        layout.addSpacing(8)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        self._code_labels: list[QLabel] = []
        for index in range(totp.RECOVERY_CODE_COUNT):
            code_label = QLabel("")
            code_label.setObjectName("RecoveryCode")
            code_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            code_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            grid.addWidget(code_label, index // 2, index % 2)
            self._code_labels.append(code_label)
        layout.addLayout(grid)

        actions = QHBoxLayout()
        actions.setSpacing(4)
        copy_all = AppButton("Copy", "link")
        save_file = AppButton("Save", "link")
        copy_all.clicked.connect(self._copy_codes)
        save_file.clicked.connect(self._save_codes)
        actions.addWidget(copy_all)
        actions.addWidget(save_file)
        actions.addStretch(1)
        layout.addLayout(actions)

        self.saved_checkbox = QCheckBox("I have saved my recovery codes")
        self.saved_checkbox.toggled.connect(self._update_finish_state)
        layout.addWidget(self.saved_checkbox)

        self.recovery_status = QLabel("")
        self.recovery_status.setObjectName("SuccessText")
        self.recovery_status.setWordWrap(True)
        self.recovery_status.hide()
        layout.addWidget(self.recovery_status)

        self.finish_button = AppButton("Enter vault", "primary")
        self.finish_button.setMinimumHeight(38)
        self.finish_button.setEnabled(False)
        self.finish_button.clicked.connect(self.finished.emit)
        layout.addWidget(self.finish_button, alignment=Qt.AlignLeft)
        layout.addStretch(1)
        return page

    # ------------------------------------------------------------- actions
    def start(self, creation: VaultCreation) -> None:
        self._creation = creation
        self.secret_label.setText(creation.totp_secret)
        self.qr_label.setPixmap(self._qr_pixmap(creation.provisioning_uri))
        self.otp.clear()
        self.scan_error.hide()
        self.saved_checkbox.setChecked(False)
        self.recovery_status.hide()
        self.finish_button.setEnabled(False)
        self.stack.setCurrentIndex(0)
        self.otp.setFocus()

    def refresh_icon(self) -> None:
        self.logo.setPixmap(icons.logo_pixmap(28))

    def _qr_pixmap(self, uri: str) -> QPixmap:
        qr = qrcode.QRCode(
            error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2
        )
        qr.add_data(uri)
        qr.make(fit=True)
        image = qr.make_image(fill_color=QR_INK, back_color="#FFFFFF").convert("RGB")
        data = image.tobytes("raw", "RGB")
        qimage = QImage(data, image.width, image.height, QImage.Format_RGB888).copy()
        return QPixmap.fromImage(
            qimage.scaled(196, 196, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    def _copy_secret(self) -> None:
        if self._creation:
            self._clipboard.copy_secret(self._creation.totp_secret, timeout_seconds=60)
            self.scan_error.hide()

    def _verify(self) -> None:
        if not self._creation:
            return
        code = self.otp.code()
        if len(code) != 6:
            self.scan_error.setText("Enter all six digits.")
            self.scan_error.show()
            return
        if not self._vault.verify_totp(code):
            self.scan_error.setText("That code is not valid. Try the next one.")
            self.scan_error.show()
            self.otp.clear()
            return
        self.scan_error.hide()
        for label, code_value in zip(self._code_labels, self._creation.recovery_codes):
            label.setText(code_value)
        self.stack.setCurrentIndex(1)

    def _copy_codes(self) -> None:
        if self._creation:
            self._clipboard.copy_secret(
                "\n".join(self._creation.recovery_codes), timeout_seconds=120
            )
            self.recovery_status.setText("Codes copied.")
            self.recovery_status.show()

    def _save_codes(self) -> None:
        if not self._creation:
            return
        default = str(Path.home() / "CipherBox-recovery-codes.txt")
        path, _ = QFileDialog.getSaveFileName(
            self, "Save recovery codes", default, "Text files (*.txt)"
        )
        if not path:
            return
        try:
            content = (
                "CipherBox recovery codes\n"
                "Each code can be used once. Keep this file offline and private.\n\n"
                + "\n".join(self._creation.recovery_codes)
                + "\n"
            )
            Path(path).write_text(content, encoding="utf-8")
        except OSError as exc:
            self.recovery_status.setObjectName("DangerText")
            self.recovery_status.setText(f"Could not save the file: {exc}")
            self.recovery_status.show()
            return
        self.recovery_status.setObjectName("SuccessText")
        self.recovery_status.setText(f"Saved to {path}")
        self.recovery_status.show()

    def _update_finish_state(self, checked: bool) -> None:
        self.finish_button.setEnabled(checked)
