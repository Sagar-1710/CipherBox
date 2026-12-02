"""Inactivity timer that asks the UI to lock the vault."""

from __future__ import annotations

from PySide6.QtCore import QObject, QTimer, Signal

DEFAULT_MINUTES = 5


class AutoLock(QObject):
    """Emit ``lock_requested`` after a period without user activity."""

    lock_requested = Signal()

    def __init__(self, timeout_minutes: int = DEFAULT_MINUTES, parent=None) -> None:
        super().__init__(parent)
        self._timeout_minutes = max(0, int(timeout_minutes))
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.lock_requested.emit)

    @property
    def is_active(self) -> bool:
        return self._timer.isActive()

    @property
    def timeout_minutes(self) -> int:
        return self._timeout_minutes

    def set_timeout(self, minutes: int) -> None:
        """Set the timeout in minutes. Zero disables auto-lock."""
        self._timeout_minutes = max(0, int(minutes))
        if self.is_active:
            self.start()

    def start(self) -> None:
        self._arm()

    def reset(self) -> None:
        """Restart the countdown after user activity."""
        if self._timeout_minutes > 0:
            self._arm()

    def stop(self) -> None:
        self._timer.stop()

    def _arm(self) -> None:
        if self._timeout_minutes <= 0:
            self._timer.stop()
            return
        self._timer.start(self._timeout_minutes * 60 * 1000)
