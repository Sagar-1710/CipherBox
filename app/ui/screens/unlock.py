"""Unlock screen: master password plus a code, verified off the UI thread."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QSequentialAnimationGroup,
    QThread,
    QTimer,
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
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
from app.ui.components.buttons import AppButton
from app.ui.components.inputs import LabeledField, OtpInput, PasswordField
from app.ui.components.typography import CapsLabel
from app.ui.components.wordmark import Wordmark
from app.ui.theme import ui_font
from app.ui.theme.colors import palette
from app.ui.theme.motion import reduce_motion

MAX_FREE_ATTEMPTS = 5
MAX_COOLDOWN_SECONDS = 300


class _AuthWorker(QThread):
    """Derive the key and verify both factors without blocking painting."""

    unlocked = Signal(object)
    password_failed = Signal(str)
    totp_failed = Signal(str)
    recovery_failed = Signal(str)

    def __init__(self, vault: VaultService, password: str, code: str, recovery: bool) -> None:
        super().__init__()
        self._vault = vault
        self._password = password
        self._code = code
        self._recovery = recovery

    def run(self) -> None:
        try:
            if self._recovery:
                result = self._vault.unlock(self._password, recovery_code=self._code)
            else:
                result = self._vault.unlock(self._password, self._code)
        except InvalidPasswordError as exc:
            self.password_failed.emit(str(exc))
        except InvalidTotpError as exc:
            self.totp_failed.emit(str(exc))
        except InvalidRecoveryCodeError as exc:
            self.recovery_failed.emit(str(exc))
        except Exception as exc:  # shown to the user, never logged with secrets
            self.totp_failed.emit(f"Could not unlock: {exc}")
        else:
            self.unlocked.emit(result)


class UnlockScreen(QWidget):
    """Verifies the master password plus a second factor."""

    unlocked = Signal(object)

    def __init__(self, vault: VaultService, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._vault = vault
        self._failed_attempts = 0
        self._cooldown_remaining = 0
        self._busy = False
        self._recovery = False
        self._worker: _AuthWorker | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 32, 40, 32)
        outer.setSpacing(0)
        outer.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)
        self._column = QWidget()
        self._column.setFixedWidth(360)
        column = QVBoxLayout(self._column)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.setAlignment(Qt.AlignHCenter)
        row.addWidget(self._column)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)

        self.logo = QLabel()
        self.logo.setPixmap(icons.logo_pixmap(36))
        self.logo.setAlignment(Qt.AlignCenter)
        column.addWidget(self.logo)
        column.addSpacing(10)

        self.wordmark = Wordmark(29)
        column.addWidget(self.wordmark, alignment=Qt.AlignHCenter)
        column.addSpacing(34)

        self.message = QLabel("")
        self.message.setObjectName("InfoBanner")
        self.message.setWordWrap(True)
        self.message.hide()
        column.addWidget(self.message)
        column.addSpacing(4)

        self.password = PasswordField("Master password")
        self.password.setMinimumHeight(40)
        self.password.returnPressed.connect(self._submit)
        self.password_field = LabeledField("Master password", self.password)
        column.addWidget(self.password_field)
        column.addSpacing(14)

        self.otp_caption = CapsLabel("Authentication code")
        column.addWidget(self.otp_caption)
        column.addSpacing(6)
        self.otp = OtpInput()
        self.otp.completed.connect(self._submit)
        column.addWidget(self.otp)

        self.recovery_input = QLineEdit()
        self.recovery_input.setPlaceholderText("XXXX-XXXX")
        self.recovery_input.setMaxLength(9)
        self.recovery_input.setMinimumHeight(40)
        self.recovery_input.returnPressed.connect(self._submit)
        self.recovery_field = LabeledField("Recovery code", self.recovery_input)
        self.recovery_field.label.hide()
        column.addWidget(self.recovery_field)
        self.recovery_input.hide()
        self.recovery_field.hide()

        column.addSpacing(10)
        self.error = QLabel("")
        self.error.setObjectName("DangerText")
        self.error.setWordWrap(True)
        self.error.hide()
        column.addWidget(self.error)
        column.addSpacing(8)

        self.unlock_button = AppButton("Unlock vault", "primary")
        self.unlock_button.setMinimumHeight(38)
        self.unlock_button.clicked.connect(self._submit)
        column.addWidget(self.unlock_button)
        column.addSpacing(8)

        self.mode_link = AppButton("Use a recovery code", "link")
        self.mode_link.clicked.connect(self._toggle_mode)
        column.addWidget(self.mode_link, alignment=Qt.AlignHCenter)

        self.cooldown_label = QLabel("")
        self.cooldown_label.setObjectName("DangerText")
        self.cooldown_label.setWordWrap(True)
        self.cooldown_label.setAlignment(Qt.AlignCenter)
        self.cooldown_label.hide()
        column.addWidget(self.cooldown_label)
        column.addSpacing(30)

        footer = QLabel("AES-256-GCM. Argon2id. Only on this PC.")
        footer.setObjectName("Faint")
        footer.setAlignment(Qt.AlignCenter)
        footer.setWordWrap(True)
        column.addWidget(footer)

        self._cooldown_timer = QTimer(self)
        self._cooldown_timer.setInterval(1000)
        self._cooldown_timer.timeout.connect(self._tick_cooldown)

    # --------------------------------------------------------------- state
    def reset(self, message: str | None = None) -> None:
        self._busy = False
        self._recovery = False
        self._failed_attempts = 0
        self._cooldown_remaining = 0
        self._cooldown_timer.stop()
        self.unlock_button.setEnabled(True)
        self.unlock_button.setText("Unlock vault")
        self.cooldown_label.hide()
        self.password.clear()
        self.otp.clear()
        self.recovery_input.clear()
        self.error.hide()
        self._apply_mode()
        self.message.setVisible(bool(message))
        if message:
            self.message.setText(message)
        self.password.setFocus()

    def _apply_mode(self) -> None:
        self.otp_caption.setVisible(not self._recovery)
        self.otp.setVisible(not self._recovery)
        self.recovery_input.setVisible(self._recovery)
        self.recovery_field.setVisible(self._recovery)
        self.mode_link.setText(
            "Use an authenticator code" if self._recovery else "Use a recovery code"
        )
        if self._recovery:
            self.recovery_input.setFocus()
        else:
            self.otp.setFocus()

    def _toggle_mode(self) -> None:
        self._recovery = not self._recovery
        self.error.hide()
        self._apply_mode()

    # ------------------------------------------------------------ attempts
    def _fail(self, message: str) -> None:
        self._failed_attempts += 1
        self.error.setText(message)
        self.error.show()
        self._shake()
        if self._failed_attempts >= MAX_FREE_ATTEMPTS:
            delay = min(
                MAX_COOLDOWN_SECONDS,
                5 * (2 ** (self._failed_attempts - MAX_FREE_ATTEMPTS)),
            )
            self._start_cooldown(delay)

    def _shake(self) -> None:
        if reduce_motion():
            return
        start = self._column.pos()
        group = QSequentialAnimationGroup(self)
        for offset in (8, -7, 5, -4, 2, 0):
            animation = QPropertyAnimation(self._column, b"pos", self)
            animation.setDuration(36)
            animation.setStartValue(start)
            animation.setEndValue(QPoint(start.x() + offset, start.y()))
            animation.setEasingCurve(QEasingCurve.OutCubic)
            group.addAnimation(animation)
        group.start()
        self._shake_animation = group

    def _start_cooldown(self, seconds: int) -> None:
        self._cooldown_remaining = seconds
        self._set_inputs_enabled(False)
        self.cooldown_label.show()
        self._update_cooldown_text()
        self._cooldown_timer.start()

    def _tick_cooldown(self) -> None:
        self._cooldown_remaining -= 1
        if self._cooldown_remaining <= 0:
            self._cooldown_timer.stop()
            self._cooldown_remaining = 0
            self._set_inputs_enabled(True)
            self.cooldown_label.hide()
            self.otp.setFocus()
            return
        self._update_cooldown_text()

    def _update_cooldown_text(self) -> None:
        self.cooldown_label.setText(
            f"Too many attempts. Try again in {self._cooldown_remaining} seconds."
        )

    def _set_inputs_enabled(self, enabled: bool) -> None:
        self.password.setEnabled(enabled)
        self.otp.setEnabled(enabled)
        self.recovery_input.setEnabled(enabled)
        self.unlock_button.setEnabled(enabled)
        self.mode_link.setEnabled(enabled)

    # ------------------------------------------------------------- submits
    def _submit(self) -> None:
        if self._busy or self._cooldown_remaining > 0:
            return
        password = self.password.text()
        if not password:
            self._show_error("Enter your master password.")
            return
        if self._recovery:
            code = self.recovery_input.text().strip()
            if not code:
                self._show_error("Enter a recovery code.")
                return
        else:
            code = self.otp.code()
            if len(code) != 6:
                self._show_error("Enter all six digits.")
                return

        self.error.hide()
        self._set_busy(True)
        worker = _AuthWorker(self._vault, password, code, self._recovery)
        worker.unlocked.connect(self._on_unlocked)
        worker.password_failed.connect(self._on_password_failed)
        worker.totp_failed.connect(self._on_totp_failed)
        worker.recovery_failed.connect(self._on_recovery_failed)
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        worker.start()

    def _show_error(self, message: str) -> None:
        self.error.setText(message)
        self.error.show()

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self._set_inputs_enabled(not busy)
        self.unlock_button.setText("Unlocking..." if busy else "Unlock vault")

    def _on_worker_finished(self) -> None:
        self._set_busy(False)

    def _on_unlocked(self, result: UnlockResult) -> None:
        self.password.clear()
        self.otp.clear()
        self.recovery_input.clear()
        self._failed_attempts = 0
        self.message.hide()
        self.unlocked.emit(result)

    def _on_password_failed(self, message: str) -> None:
        self.password.clear()
        self._fail(message or "Incorrect master password.")
        self.password.setFocus()

    def _on_totp_failed(self, message: str) -> None:
        self.otp.clear()
        self._fail(message or "That code is incorrect or has expired.")
        self.otp.setFocus()

    def _on_recovery_failed(self, message: str) -> None:
        self.recovery_input.clear()
        self._fail(message or "That recovery code is not valid.")
        self.recovery_input.setFocus()
