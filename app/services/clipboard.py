"""Clipboard handling that clears copied secrets after a timeout."""

from __future__ import annotations

import ctypes
import struct
import sys
import time

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QClipboard, QGuiApplication

DEFAULT_TIMEOUT_SECONDS = 20

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

# Documented Windows formats that keep a copy out of Win+V history and cloud
# clipboard sync, the way password managers mark secrets.
_HISTORY_FORMATS = (
    "ExcludeClipboardContentFromMonitorProcessing",
    "CanIncludeInClipboardHistory",
    "CanUploadToCloudClipboard",
)

_OPEN_ATTEMPTS = 10
_OPEN_RETRY_SECONDS = 0.02

_win32_api: tuple | None = None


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


def _win32() -> tuple | None:
    """Return (user32, kernel32) with explicit signatures, or None."""
    global _win32_api
    if sys.platform != "win32":
        return None
    if _win32_api is None:
        try:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            user32.OpenClipboard.argtypes = [ctypes.c_void_p]
            user32.OpenClipboard.restype = ctypes.c_int
            user32.CloseClipboard.restype = ctypes.c_int
            user32.EmptyClipboard.restype = ctypes.c_int
            user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
            user32.SetClipboardData.restype = ctypes.c_void_p
            user32.RegisterClipboardFormatW.argtypes = [ctypes.c_wchar_p]
            user32.RegisterClipboardFormatW.restype = ctypes.c_uint
            kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
            kernel32.GlobalAlloc.restype = ctypes.c_void_p
            kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
            kernel32.GlobalLock.restype = ctypes.c_void_p
            kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
            kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
            kernel32.GlobalFree.restype = ctypes.c_void_p
            _win32_api = (user32, kernel32)
        except (AttributeError, OSError):
            return None
    return _win32_api


def _open_clipboard(user32) -> bool:
    """Another process can hold the clipboard open briefly, so retry."""
    for _ in range(_OPEN_ATTEMPTS):
        if user32.OpenClipboard(None):
            return True
        time.sleep(_OPEN_RETRY_SECONDS)
    return False


def _write_format(user32, kernel32, fmt: int, payload: bytes) -> bool:
    handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(payload))
    if not handle:
        return False
    pointer = kernel32.GlobalLock(handle)
    if not pointer:
        kernel32.GlobalFree(handle)
        return False
    try:
        ctypes.memmove(pointer, payload, len(payload))
    finally:
        kernel32.GlobalUnlock(handle)
    if not user32.SetClipboardData(fmt, handle):
        kernel32.GlobalFree(handle)
        return False
    return True


def _mark_private(user32, kernel32) -> None:
    """Tag the current clipboard contents as a secret for clipboard managers."""
    payload = struct.pack("<I", 0)
    for name in _HISTORY_FORMATS:
        fmt = user32.RegisterClipboardFormatW(name)
        if fmt:
            _write_format(user32, kernel32, fmt, payload)


def _native_copy(text: str) -> bool:
    """Put text on the Windows clipboard without history or cloud sync."""
    api = _win32()
    if api is None:
        return False
    user32, kernel32 = api
    if not _open_clipboard(user32):
        return False
    try:
        if not user32.EmptyClipboard():
            return False
        if not _write_format(
            user32, kernel32, CF_UNICODETEXT, text.encode("utf-16-le") + b"\x00\x00"
        ):
            return False
        _mark_private(user32, kernel32)
        return True
    finally:
        user32.CloseClipboard()


def _native_clear() -> bool:
    api = _win32()
    if api is None:
        return False
    user32, _kernel32 = api
    if not _open_clipboard(user32):
        return False
    try:
        return bool(user32.EmptyClipboard())
    finally:
        user32.CloseClipboard()


def _write_clipboard(text: str) -> None:
    if _native_copy(text):
        return
    _get_clipboard().setText(text)


def _clear_clipboard() -> None:
    if _native_clear():
        return
    clipboard = _get_clipboard()
    clipboard.clear()
    if clipboard.text():
        # Some clipboard owners ignore clear(); an empty write always wins.
        clipboard.setText("")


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
        _write_clipboard(text)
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
        _clear_clipboard()
        self._last_text = ""
        self._sequence = None
        self.cleared.emit()

    def clear_now(self) -> None:
        self._timer.stop()
        self._clear_if_unchanged()

    def stop(self) -> None:
        """Cancel the pending timer without touching the clipboard."""
        self._timer.stop()
