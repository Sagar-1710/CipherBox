"""Clipboard handling that clears copied secrets after a timeout."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QClipboard, QGuiApplication

DEFAULT_TIMEOUT_SECONDS = 20


def _get_clipboard() -> QClipboard:
    return QGuiApplication.clipboard()


def _clipboard_sequence() -> int | None:
    """Windows clipboard change counter, or None on other platforms.

    The counter changes whenever any application writes to the clipboard,
    which is a more reliable ownership test than comparing text back.
    """
    if sys.platform != "win32":
        return None
    try:
        return int(ctypes.windll.user32.GetClipboardSequenceNumber())
    except Exception:
        return None


class ClipboardService(QObject):
    """Copy text and clear it again, but only if it is still ours.

    Checking the clipboard content first avoids deleting whatever the user
    copied in the meantime.
    """

    cleared = Signal()

    def __init__(self, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS, parent=None) -> None:
        super().__init__(parent)
        self._timeout_seconds = max(1, int(timeout_seconds))
        self._last_text = ""
        self._sequence: int | None = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._clear_if_unchanged)

    @property
    def timeout_seconds(self) -> int:
        return self._timeout_seconds

    def set_timeout(self, seconds: int) -> None:
        self._timeout_seconds = max(1, int(seconds))

    def copy_secret(self, text: str, timeout_seconds: int | None = None) -> None:
        """Copy a sensitive value and schedule its removal."""
        if not text:
            return
        clipboard = _get_clipboard()
        clipboard.setText(text)
        self._last_text = text
        self._sequence = _clipboard_sequence()
        timeout = self._timeout_seconds if timeout_seconds is None else timeout_seconds
        self._timer.start(max(1, int(timeout)) * 1000)

    def _still_ours(self, clipboard: QClipboard) -> bool:
        """True when the clipboard has not been replaced since our copy."""
        sequence = _clipboard_sequence()
        if (
            self._sequence is not None
            and sequence is not None
            and sequence == self._sequence
        ):
            return True
        return bool(self._last_text) and clipboard.text() == self._last_text

    def _clear_if_unchanged(self) -> None:
        clipboard = _get_clipboard()
        if not self._still_ours(clipboard):
            return
        clipboard.clear()
        if clipboard.text():
            # Some clipboard owners ignore clear(); an empty write always wins.
            clipboard.setText("")
        self._last_text = ""
        self._sequence = None
        self.cleared.emit()

    def clear_now(self) -> None:
        self._timer.stop()
        self._clear_if_unchanged()

    def stop(self) -> None:
        """Cancel the pending timer without touching the clipboard."""
        self._timer.stop()
