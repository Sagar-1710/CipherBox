"""Vault creation with a brand panel, and the stepped 2FA setup."""

from __future__ import annotations

from pathlib import Path

import qrcode
from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPen, QPixmap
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
from app.ui.components.aurora import apply_shadow, paint_brand_panel
from app.ui.components.buttons import AppButton, IconButton
from app.ui.components.cards import Card, Divider
from app.ui.components.inputs import (
    LabeledField,
    OtpInput,
    PasswordChecklist,
    PasswordField,
    StrengthMeter,
)
from app.ui.components.wordmark import Wordmark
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
    column.setSpacing(16)
    row.addWidget(column_widget)
    row.addStretch(1)
    outer.addLayout(row)
    outer.addStretch(1)
    return outer, column


class _Feature(QWidget):
    def __init__(self, icon_name: str, title: str, caption: str, parent=None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(14)
        badge = QLabel()
        badge.setFixedSize(38, 38)
        badge.setAlignment(Qt.AlignCenter)
        badge.setPixmap(icons.pixmap(icon_name, "#FFFFFF", 19))
        badge.setStyleSheet(
            "background: rgba(255,255,255,0.14); border-radius: 12px;"
        )
        row.addWidget(badge, alignment=Qt.AlignTop)
        text = QVBoxLayout()
        text.setSpacing(2)
        heading = QLabel(title)
        heading.setStyleSheet("color: #FFFFFF; font-weight: 600; font-size: 14px;")
        text.addWidget(heading)
        body = QLabel(caption)
        body.setStyleSheet("color: rgba(255,255,255,0.72); font-size: 12px;")
        body.setWordWrap(True)
        text.addWidget(body)
        row.addLayout(text, 1)


class BrandPanel(QWidget):
    """Gradient brand column with the three local-security promises."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumWidth(320)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 36, 34, 34)
        layout.setSpacing(0)
        layout.addStretch(1)

        logo = QLabel()
        logo.setPixmap(icons.logo_pixmap(58))
        layout.addWidget(logo)
        layout.addSpacing(12)
        wordmark = Wordmark(30)
        layout.addWidget(wordmark)

        tagline = QLabel("A quiet, private place for every password.")
        tagline.setStyleSheet("color: rgba(255,255,255,0.75); font-size: 13px;")
        tagline.setWordWrap(True)
        layout.addWidget(tagline)
        layout.addSpacing(34)

        for icon_name, title, caption in (
            ("shield-check", "Encrypted locally", "AES-256-GCM data with an Argon2id-derived key."),
            ("key", "Two-factor protected", "TOTP codes plus ten single-use recovery codes."),
            ("cloud-off", "No cloud", "No accounts, no telemetry, nothing leaves this PC."),
        ):
            layout.addWidget(_Feature(icon_name, title, caption))
            layout.addSpacing(16)
        layout.addStretch(1)

        note = QLabel("Your master password is never stored.")
        note.setStyleSheet("color: rgba(255,255,255,0.55); font-size: 11px;")
        layout.addWidget(note)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        paint_brand_panel(painter, QRectF(self.rect()), palette())
        painter.setPen(QPen(QColor(255, 255, 255, 40), 1))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 20, 20)
        painter.end()


class CreateVaultScreen(QWidget):
    """First-run screen: choose the master password."""

    vault_created = Signal(object)

    def __init__(self, vault: VaultService, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._vault = vault

        root = QHBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(24)
        root.addWidget(BrandPanel(), 5)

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
        holder_layout.setContentsMargins(12, 18, 12, 18)
        holder_layout.setSpacing(0)
        row = QHBoxLayout()
        row.addStretch(1)
        column = QWidget()
        column.setFixedWidth(430)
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
        root.addWidget(right, 6)

        title = QLabel("Create your vault")
        title.setObjectName("Title")
        form.addWidget(title)

        subtitle = QLabel(
            "Choose one strong master password. It encrypts everything in CipherBox "
            "and is never stored anywhere."
        )
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)
        form.addWidget(subtitle)
        form.addSpacing(4)

        card = Card(margins=(24, 22, 24, 22), spacing=14)
        apply_shadow(card, blur=30, dy=8, alpha=80)

        self.password = PasswordField("Master password")
        self.password_field = LabeledField("Master password", self.password)
        card.add(self.password_field)

        self.confirm = PasswordField("Repeat master password")
        self.confirm_field = LabeledField("Confirm master password", self.confirm)
        card.add(self.confirm_field)

        self.meter = StrengthMeter()
        card.add(self.meter)

        self.checklist = PasswordChecklist()
        card.add(self.checklist)

        hint = QLabel(
            f"Use at least {MIN_MASTER_PASSWORD_LENGTH} characters. A long passphrase "
            "of three or four words is easier to remember and harder to guess."
        )
        hint.setObjectName("Faint")
        hint.setWordWrap(True)
        card.add(hint)
        card.add(Divider())

        self.error = QLabel("")
        self.error.setObjectName("ErrorBanner")
        self.error.setWordWrap(True)
        self.error.hide()
        card.add(self.error)

        self.create_button = AppButton("Create vault", "primary")
        self.create_button.setMinimumHeight(46)
        self.create_button.clicked.connect(self._create)
        card.add(self.create_button)
        form.addWidget(card)
        form.addStretch(1)

        footnote = QLabel(
            "Your master password cannot be recovered. Keep a copy somewhere safe."
        )
        footnote.setObjectName("Faint")
        footnote.setAlignment(Qt.AlignCenter)
        footnote.setWordWrap(True)
        form.addWidget(footnote)

        self.password.textChanged.connect(self._on_password_changed)
        self.confirm.returnPressed.connect(self._create)
        self.password.returnPressed.connect(self.confirm.setFocus)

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
        self.create_button.setText("Creating encrypted vault...")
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
    """Four-step progress rail for the 2FA setup."""

    STEPS = ("Password", "Scan", "Verify", "Recovery")

    def __init__(self, current: int = 0, parent=None) -> None:
        super().__init__(parent)
        self._current = current
        self.setFixedHeight(58)
        self.setMinimumWidth(440)

    def set_current(self, index: int) -> None:
        self._current = index
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        return QSize(520, 58)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt naming
        active = palette()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        count = len(self.STEPS)
        margin = 26
        span = self.width() - margin * 2
        step = span / (count - 1)
        centers = [margin + index * step for index in range(count)]
        radius = 13

        for index in range(count - 1):
            x1 = centers[index] + radius + 5
            x2 = centers[index + 1] - radius - 5
            painter.setPen(QPen(QColor(active.border_strong), 2, Qt.SolidLine, Qt.RoundCap))
            if index < self._current:
                painter.setPen(QPen(QColor(active.accent), 2, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(int(x1), radius + 8, int(x2), radius + 8)

        font = QFont(self.font())
        font.setPixelSize(10)
        font.setWeight(QFont.DemiBold)
        for index, center in enumerate(centers):
            rect = QRectF(center - radius, 8, radius * 2, radius * 2)
            if index < self._current:
                gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
                gradient.setColorAt(0.0, QColor(active.accent))
                gradient.setColorAt(1.0, QColor(active.accent_2))
                painter.setPen(Qt.NoPen)
                painter.setBrush(gradient)
                painter.drawEllipse(rect)
                painter.setPen(QColor(active.text_on_accent))
                font.setPixelSize(11)
                painter.setFont(font)
                painter.drawText(rect, Qt.AlignCenter, "\u2713")
            elif index == self._current:
                painter.setPen(QPen(QColor(active.accent), 2))
                painter.setBrush(QColor(active.accent_soft))
                painter.drawEllipse(rect)
                painter.setPen(QColor(active.text))
                font.setPixelSize(11)
                painter.setFont(font)
                painter.drawText(rect, Qt.AlignCenter, str(index + 1))
            else:
                painter.setPen(QPen(QColor(active.border_strong), 1.5))
                painter.setBrush(QColor(active.card))
                painter.drawEllipse(rect)
                painter.setPen(QColor(active.text_muted))
                font.setPixelSize(11)
                painter.setFont(font)
                painter.drawText(rect, Qt.AlignCenter, str(index + 1))

            font.setPixelSize(10)
            font.setWeight(QFont.Medium)
            painter.setFont(font)
            painter.setPen(
                QColor(
                    active.text
                    if index <= self._current
                    else active.text_muted
                )
            )
            painter.drawText(
                QRectF(center - 50, 38, 100, 16), Qt.AlignCenter, self.STEPS[index].upper()
            )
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

        _, column = _centered_column(self, 660)

        self.logo = QLabel()
        self.logo.setPixmap(icons.logo_pixmap(42))
        self.logo.setAlignment(Qt.AlignCenter)
        column.addWidget(self.logo)

        self.stepper = Stepper(1)
        column.addWidget(self.stepper)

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
        layout.setSpacing(14)

        title = QLabel("Set up two-factor authentication")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel(
            "Scan this code with any authenticator app, such as Microsoft "
            "Authenticator, Google Authenticator or 1Password."
        )
        subtitle.setObjectName("Muted")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        card = Card(margins=(24, 22, 24, 22), spacing=16)
        apply_shadow(card, blur=30, dy=8, alpha=80)
        row = QHBoxLayout()
        row.setSpacing(24)

        self.qr_label = QLabel()
        self.qr_label.setFixedSize(224, 224)
        self.qr_label.setAlignment(Qt.AlignCenter)
        self.qr_label.setStyleSheet(
            "background: #FFFFFF; border-radius: 18px; padding: 10px;"
        )
        apply_shadow(self.qr_label, blur=30, dy=0, alpha=90, color=QColor(palette().accent))
        row.addWidget(self.qr_label, alignment=Qt.AlignTop)

        right = QVBoxLayout()
        right.setSpacing(9)
        secret_caption = QLabel("SETUP KEY")
        secret_caption.setObjectName("FieldLabel")
        right.addWidget(secret_caption)

        secret_row = QHBoxLayout()
        secret_row.setSpacing(6)
        self.secret_label = QLabel("")
        self.secret_label.setObjectName("OtpSecret")
        self.secret_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.secret_label.setWordWrap(True)
        secret_row.addWidget(self.secret_label, 1)
        copy_secret = IconButton("copy", 17, palette().text_muted, "Copy setup key")
        copy_secret.clicked.connect(self._copy_secret)
        secret_row.addWidget(copy_secret, alignment=Qt.AlignTop)
        right.addLayout(secret_row)

        hint = QLabel("Enter the six-digit code shown in your app to confirm the setup.")
        hint.setObjectName("Faint")
        hint.setWordWrap(True)
        right.addWidget(hint)
        right.addSpacing(4)

        otp_caption = QLabel("VERIFICATION CODE")
        otp_caption.setObjectName("FieldLabel")
        right.addWidget(otp_caption)
        self.otp = OtpInput()
        right.addWidget(self.otp)
        self.otp.completed.connect(self._verify)

        self.scan_error = QLabel("")
        self.scan_error.setObjectName("DangerText")
        self.scan_error.setWordWrap(True)
        self.scan_error.hide()
        right.addWidget(self.scan_error)

        self.verify_button = AppButton("Verify and continue", "primary")
        self.verify_button.setMinimumHeight(44)
        self.verify_button.clicked.connect(self._verify)
        right.addWidget(self.verify_button)

        row.addLayout(right, 1)
        card.body.addLayout(row)
        layout.addWidget(card)

        note = QLabel(
            "CipherBox works offline. The setup key is encrypted inside your vault "
            "and is only readable while the vault is unlocked."
        )
        note.setObjectName("Faint")
        note.setAlignment(Qt.AlignCenter)
        note.setWordWrap(True)
        layout.addWidget(note)
        return page

    # ------------------------------------------------------------ step two
    def _build_recovery_step(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        title = QLabel("Save your recovery codes")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel(
            "Each code unlocks your vault once if you lose access to your "
            "authenticator app. They are shown only this time."
        )
        subtitle.setObjectName("Muted")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        card = Card(margins=(24, 22, 24, 22), spacing=14)
        apply_shadow(card, blur=30, dy=8, alpha=80)
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        self._code_labels: list[QLabel] = []
        for index in range(totp.RECOVERY_CODE_COUNT):
            code_label = QLabel("")
            code_label.setObjectName("RecoveryCode")
            code_label.setAlignment(Qt.AlignCenter)
            code_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            grid.addWidget(code_label, index // 2, index % 2)
            self._code_labels.append(code_label)
        card.body.addLayout(grid)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        copy_all = AppButton("Copy all", "secondary", "copy")
        save_file = AppButton("Save to file", "secondary", "download")
        copy_all.clicked.connect(self._copy_codes)
        save_file.clicked.connect(self._save_codes)
        actions.addWidget(copy_all)
        actions.addWidget(save_file)
        actions.addStretch(1)
        card.body.addLayout(actions)

        warning = QLabel(
            "Store these codes somewhere safe and offline. Anyone with a code and "
            "your master password can unlock the vault."
        )
        warning.setObjectName("Faint")
        warning.setWordWrap(True)
        card.body.addWidget(warning)

        self.saved_checkbox = QCheckBox("I have saved my recovery codes")
        self.saved_checkbox.toggled.connect(self._update_finish_state)
        card.body.addWidget(self.saved_checkbox)

        self.recovery_status = QLabel("")
        self.recovery_status.setObjectName("SuccessText")
        self.recovery_status.setWordWrap(True)
        self.recovery_status.hide()
        card.body.addWidget(self.recovery_status)

        self.finish_button = AppButton("Enter vault", "primary")
        self.finish_button.setMinimumHeight(46)
        self.finish_button.setEnabled(False)
        self.finish_button.clicked.connect(self.finished.emit)
        card.body.addWidget(self.finish_button)

        layout.addWidget(card)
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
        self.refresh_icon()
        self.otp.setFocus()

    def refresh_icon(self) -> None:
        self.logo.setPixmap(icons.logo_pixmap(42))

    def _qr_pixmap(self, uri: str) -> QPixmap:
        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=2)
        qr.add_data(uri)
        qr.make(fit=True)
        image = qr.make_image(fill_color=QR_INK, back_color="#FFFFFF").convert("RGB")
        data = image.tobytes("raw", "RGB")
        qimage = QImage(data, image.width, image.height, QImage.Format_RGB888).copy()
        return QPixmap.fromImage(
            qimage.scaled(204, 204, Qt.KeepAspectRatio, Qt.SmoothTransformation)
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
            self.scan_error.setText("That code is incorrect or has expired. Try the next one.")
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
            self.recovery_status.setText("Recovery codes copied. Clipboard clears shortly.")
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
