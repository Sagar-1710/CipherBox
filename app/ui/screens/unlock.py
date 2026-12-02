"""Unlock screen: master password, then TOTP code or a recovery code."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QSequentialAnimationGroup,
    QTimer,
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.vault import (
    InvalidPasswordError,
    InvalidRecoveryCodeError,
    InvalidTotpError,
    UnlockResult,
    VaultService,
)
from app.ui.components import icons
from app.ui.components.aurora import apply_shadow
from app.ui.components.buttons import AppButton
from app.ui.components.cards import Card
from app.ui.components.inputs import LabeledField, OtpInput, PasswordField
from app.ui.components.wordmark import Wordmark

MAX_FREE_ATTEMPTS = 5
MAX_COOLDOWN_SECONDS = 300


class _PageStack(QStackedWidget):
    """Stacked pages that size themselves to the visible page only."""

    def sizeHint(self):  # noqa: N802 - Qt naming
        current = self.currentWidget()
        return current.sizeHint() if current is not None else super().sizeHint()

    def minimumSizeHint(self):  # noqa: N802 - Qt naming
        current = self.currentWidget()
        return (
            current.minimumSizeHint()
            if current is not None
            else super().minimumSizeHint()
        )


class UnlockScreen(QWidget):
    """Verifies the master password plus a second factor."""

    unlocked = Signal(object)

    def __init__(self, vault: VaultService, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._vault = vault
        self._password = ""
        self._failed_attempts = 0
        self._cooldown_remaining = 0
        self._busy = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 32, 40, 32)
        outer.setSpacing(0)
        outer.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)
        column_widget = QWidget()
        column_widget.setFixedWidth(440)
        column = QVBoxLayout(column_widget)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(14)
        column.setAlignment(Qt.AlignHCenter)
        row.addWidget(column_widget)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)

        self.logo = QLabel()
        self.logo.setPixmap(icons.logo_pixmap(64))
        self.logo.setAlignment(Qt.AlignCenter)
        column.addWidget(self.logo)

        wordmark = Wordmark(26)
        column.addWidget(wordmark, alignment=Qt.AlignHCenter)

        self.title = QLabel("Unlock your vault")
        self.title.setObjectName("Title")
        self.title.setAlignment(Qt.AlignCenter)
        column.addWidget(self.title)

        self.subtitle = QLabel("Enter your master password to continue.")
        self.subtitle.setObjectName("Muted")
        self.subtitle.setAlignment(Qt.AlignCenter)
        self.subtitle.setWordWrap(True)
        column.addWidget(self.subtitle)
        column.addSpacing(4)

        self.message = QLabel("")
        self.message.setObjectName("InfoBanner")
        self.message.setWordWrap(True)
        self.message.hide()
        column.addWidget(self.message)

        self.card = Card(margins=(24, 22, 24, 22), spacing=14)
        apply_shadow(self.card, blur=40, dy=14, alpha=100)
        self.stack = _PageStack()
        self.stack.addWidget(self._build_password_step())
        self.stack.addWidget(self._build_otp_step())
        self.stack.addWidget(self._build_recovery_step())
        self.card.add(self.stack)

        self.cooldown_label = QLabel("")
        self.cooldown_label.setObjectName("DangerText")
        self.cooldown_label.setWordWrap(True)
        self.cooldown_label.setAlignment(Qt.AlignCenter)
        self.cooldown_label.hide()
        self.card.add(self.cooldown_label)
        column.addWidget(self.card)

        footer = QLabel("Protected with AES-256-GCM and Argon2id. Everything stays on this PC.")
        footer.setObjectName("Faint")
        footer.setAlignment(Qt.AlignCenter)
        footer.setWordWrap(True)
        column.addWidget(footer)

        self._cooldown_timer = QTimer(self)
        self._cooldown_timer.setInterval(1000)
        self._cooldown_timer.timeout.connect(self._tick_cooldown)

    # --------------------------------------------------------------- pages
    def _build_password_step(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self.password = PasswordField("Master password")
        self.password_field = LabeledField("Master password", self.password)
        layout.addWidget(self.password_field)
        self.password.returnPressed.connect(self._submit_password)

        self.password_error = QLabel("")
        self.password_error.setObjectName("DangerText")
        self.password_error.setWordWrap(True)
        self.password_error.hide()
        layout.addWidget(self.password_error)

        self.continue_button = AppButton("Continue", "primary")
        self.continue_button.setMinimumHeight(44)
        self.continue_button.clicked.connect(self._submit_password)
        layout.addWidget(self.continue_button)
        return page

    def _build_otp_step(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        caption = QLabel("TWO-FACTOR AUTHENTICATION")
        caption.setObjectName("FieldLabel")
        layout.addWidget(caption)

        info = QLabel(
            "Enter the six-digit code from your authenticator app for CipherBox."
        )
        info.setObjectName("Muted")
        info.setWordWrap(True)
        layout.addWidget(info)

        self.otp = OtpInput()
        self.otp.completed.connect(self._submit_otp)
        layout.addWidget(self.otp)

        self.otp_error = QLabel("")
        self.otp_error.setObjectName("DangerText")
        self.otp_error.setWordWrap(True)
        self.otp_error.hide()
        layout.addWidget(self.otp_error)

        self.unlock_button = AppButton("Unlock vault", "primary")
        self.unlock_button.setMinimumHeight(44)
        self.unlock_button.clicked.connect(self._submit_otp)
        layout.addWidget(self.unlock_button)

        links = QHBoxLayout()
        links.setSpacing(4)
        self.use_recovery = AppButton("Use a recovery code", "link")
        self.use_recovery.clicked.connect(self._show_recovery)
        back = AppButton("Back", "link")
        back.clicked.connect(self._back_to_password)
        links.addWidget(self.use_recovery)
        links.addStretch(1)
        links.addWidget(back)
        layout.addLayout(links)
        return page

    def _build_recovery_step(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        caption = QLabel("RECOVERY CODE")
        caption.setObjectName("FieldLabel")
        layout.addWidget(caption)

        info = QLabel(
            "Enter one of the recovery codes you saved when you created the vault. "
            "Each code can only be used once."
        )
        info.setObjectName("Muted")
        info.setWordWrap(True)
        layout.addWidget(info)

        self.recovery_input = QLineEdit()
        self.recovery_input.setPlaceholderText("XXXX-XXXX")
        self.recovery_input.setMaxLength(9)
        self.recovery_input.setMinimumHeight(44)
        self.recovery_field = LabeledField("Recovery code", self.recovery_input)
        self.recovery_field.label.hide()
        layout.addWidget(self.recovery_field)
        self.recovery_input.returnPressed.connect(self._submit_recovery)

        self.recovery_error = QLabel("")
        self.recovery_error.setObjectName("DangerText")
        self.recovery_error.setWordWrap(True)
        self.recovery_error.hide()
        layout.addWidget(self.recovery_error)

        self.recovery_button = AppButton("Unlock with recovery code", "primary")
        self.recovery_button.setMinimumHeight(44)
        self.recovery_button.clicked.connect(self._submit_recovery)
        layout.addWidget(self.recovery_button)

        switch = AppButton("Use my authenticator code instead", "link")
        switch.clicked.connect(self._show_otp)
        layout.addWidget(switch, alignment=Qt.AlignLeft)
        return page

    # ------------------------------------------------------------- state
    def reset(self, message: str | None = None) -> None:
        self._password = ""
        self._busy = False
        self._failed_attempts = 0
        self._cooldown_remaining = 0
        self._cooldown_timer.stop()
        self.stack.setEnabled(True)
        self.cooldown_label.hide()
        self.password.clear()
        self.otp.clear()
        self.recovery_input.clear()
        for label in (self.password_error, self.otp_error, self.recovery_error):
            label.hide()
        self.message.setVisible(bool(message))
        if message:
            self.message.setText(message)
        self.stack.setCurrentIndex(0)
        self.subtitle.setText("Enter your master password to continue.")
        self.password.setFocus()

    def _show_otp(self) -> None:
        self.otp_error.hide()
        self.stack.setCurrentIndex(1)
        self.stack.updateGeometry()
        self.subtitle.setText("Confirm the second factor to unlock CipherBox.")
        self.otp.clear()
        self.otp.setFocus()

    def _show_recovery(self) -> None:
        self.recovery_error.hide()
        self.stack.setCurrentIndex(2)
        self.stack.updateGeometry()
        self.subtitle.setText("Use one of your saved recovery codes.")
        self.recovery_input.clear()
        self.recovery_input.setFocus()

    def _back_to_password(self) -> None:
        self._password = ""
        self.password.clear()
        self.otp_error.hide()
        self.stack.setCurrentIndex(0)
        self.stack.updateGeometry()
        self.subtitle.setText("Enter your master password to continue.")
        self.password.setFocus()

    # ------------------------------------------------------------ attempts
    def _fail(self, label: QLabel, message: str) -> None:
        self._failed_attempts += 1
        label.setText(message)
        label.show()
        self._shake()
        if self._failed_attempts >= MAX_FREE_ATTEMPTS:
            delay = min(
                MAX_COOLDOWN_SECONDS,
                5 * (2 ** (self._failed_attempts - MAX_FREE_ATTEMPTS)),
            )
            self._start_cooldown(delay)

    def _shake(self) -> None:
        start = self.card.pos()
        group = QSequentialAnimationGroup(self)
        offsets = (10, -9, 7, -5, 3, 0)
        duration = 38
        for offset in offsets:
            animation = QPropertyAnimation(self.card, b"pos", self)
            animation.setDuration(duration)
            animation.setStartValue(start)
            animation.setEndValue(QPoint(start.x() + offset, start.y()))
            group.addAnimation(animation)
        group.start()
        self._shake_animation = group

    def _start_cooldown(self, seconds: int) -> None:
        self._cooldown_remaining = seconds
        self.stack.setEnabled(False)
        self.cooldown_label.show()
        self._update_cooldown_text()
        self._cooldown_timer.start()

    def _tick_cooldown(self) -> None:
        self._cooldown_remaining -= 1
        if self._cooldown_remaining <= 0:
            self._cooldown_timer.stop()
            self._cooldown_remaining = 0
            self.stack.setEnabled(True)
            self.cooldown_label.hide()
            self.otp.setFocus()
            return
        self._update_cooldown_text()

    def _update_cooldown_text(self) -> None:
        self.cooldown_label.setText(
            f"Too many failed attempts. Try again in {self._cooldown_remaining} seconds."
        )

    def _set_busy(self, busy: bool, button: AppButton) -> None:
        self._busy = busy
        button.setEnabled(not busy)
        self.stack.setEnabled(not busy)
        if busy:
            QApplication.setOverrideCursor(Qt.WaitCursor)
        else:
            QApplication.restoreOverrideCursor()

    # ------------------------------------------------------------- submits
    def _submit_password(self) -> None:
        if self._busy or self._cooldown_remaining > 0:
            return
        password = self.password.text()
        if not password:
            self.password_error.setText("Enter your master password.")
            self.password_error.show()
            return
        self.password_error.hide()
        self._set_busy(True, self.continue_button)
        try:
            valid = self._vault.verify_master_password(password)
        except Exception as exc:
            self._set_busy(False, self.continue_button)
            self.password_error.setText(f"Could not unlock: {exc}")
            self.password_error.show()
            return
        self._set_busy(False, self.continue_button)
        if not valid:
            self.password.clear()
            self._fail(self.password_error, "Incorrect master password.")
            return
        self._password = password
        self._show_otp()

    def _submit_otp(self) -> None:
        if self._busy or self._cooldown_remaining > 0:
            return
        code = self.otp.code()
        if len(code) != 6:
            self.otp_error.setText("Enter all six digits.")
            self.otp_error.show()
            return
        self.otp_error.hide()
        self._set_busy(True, self.unlock_button)
        try:
            result = self._vault.unlock(self._password, code)
        except InvalidPasswordError:
            self._set_busy(False, self.unlock_button)
            self._password = ""
            self.password.clear()
            self.stack.setCurrentIndex(0)
            self._fail(self.password_error, "Incorrect master password.")
            return
        except InvalidTotpError:
            self._set_busy(False, self.unlock_button)
            self.otp.clear()
            self._fail(self.otp_error, "That code is incorrect or has expired.")
            return
        except Exception as exc:
            self._set_busy(False, self.unlock_button)
            self._fail(self.otp_error, f"Could not unlock: {exc}")
            return
        self._set_busy(False, self.unlock_button)
        self._finish(result)

    def _submit_recovery(self) -> None:
        if self._busy or self._cooldown_remaining > 0:
            return
        code = self.recovery_input.text().strip()
        if not code:
            self.recovery_error.setText("Enter a recovery code.")
            self.recovery_error.show()
            return
        self.recovery_error.hide()
        self._set_busy(True, self.recovery_button)
        try:
            result = self._vault.unlock(self._password, recovery_code=code)
        except InvalidPasswordError:
            self._set_busy(False, self.recovery_button)
            self._password = ""
            self.stack.setCurrentIndex(0)
            self._fail(self.password_error, "Incorrect master password.")
            return
        except InvalidRecoveryCodeError:
            self._set_busy(False, self.recovery_button)
            self.recovery_input.clear()
            self._fail(self.recovery_error, "That recovery code is not valid.")
            return
        except Exception as exc:
            self._set_busy(False, self.recovery_button)
            self._fail(self.recovery_error, f"Could not unlock: {exc}")
            return
        self._set_busy(False, self.recovery_button)
        self._finish(result)

    def _finish(self, result: UnlockResult) -> None:
        self._password = ""
        self.password.clear()
        self.otp.clear()
        self.recovery_input.clear()
        self._failed_attempts = 0
        self.message.hide()
        self.unlocked.emit(result)
