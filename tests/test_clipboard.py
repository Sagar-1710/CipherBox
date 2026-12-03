"""Tests for clipboard auto-clear ownership detection."""

import os
import ctypes

import pytest

import app.services.clipboard as clipboard_module
from app.services.clipboard import ClipboardService


class FakeClipboard:
    def __init__(self) -> None:
        self.value = ""
        self.clear_calls = 0
        self.clear_works = True

    def setText(self, text: str) -> None:  # noqa: N802 - Qt naming
        self.value = text

    def text(self) -> str:
        return self.value

    def clear(self) -> None:
        self.clear_calls += 1
        if self.clear_works:
            self.value = ""


@pytest.fixture(scope="module")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield app


@pytest.fixture
def fake_clipboard(monkeypatch):
    fake = FakeClipboard()
    monkeypatch.setattr(clipboard_module, "_get_clipboard", lambda: fake)
    # Keep tests off the real Windows clipboard.
    monkeypatch.setattr(clipboard_module, "_native_copy", lambda text: False)
    monkeypatch.setattr(clipboard_module, "_native_clear", lambda: False)
    return fake


class FakeKernel32:
    def __init__(self) -> None:
        self._buffers = []

    def GlobalAlloc(self, flags, size):  # noqa: N802 - Win32 naming
        buffer = ctypes.create_string_buffer(size)
        self._buffers.append(buffer)
        return ctypes.addressof(buffer)

    def GlobalLock(self, handle):  # noqa: N802 - Win32 naming
        return handle

    def GlobalUnlock(self, handle):  # noqa: N802 - Win32 naming
        return 1

    def GlobalFree(self, handle):  # noqa: N802 - Win32 naming
        return None


class FakeUser32:
    def __init__(self) -> None:
        self.names: dict[int, str] = {}
        self.written: dict[int, bytes] = {}

    def RegisterClipboardFormatW(self, name):  # noqa: N802 - Win32 naming
        fmt = 50000 + len(self.names)
        self.names[fmt] = name
        return fmt

    def SetClipboardData(self, fmt, handle):  # noqa: N802 - Win32 naming
        self.written[fmt] = ctypes.string_at(handle, 4)
        return handle


def test_clears_when_sequence_number_is_unchanged(qapp, fake_clipboard, monkeypatch):
    monkeypatch.setattr(clipboard_module, "_clipboard_sequence", lambda: 42)
    service = ClipboardService(20)
    service.copy_secret("secret-value")
    service._timer.stop()
    service._clear_if_unchanged()
    assert fake_clipboard.text() == ""


def test_clears_when_text_matches_even_if_sequence_moved(qapp, fake_clipboard, monkeypatch):
    readings = iter([10, 11])
    monkeypatch.setattr(clipboard_module, "_clipboard_sequence", lambda: next(readings))
    service = ClipboardService(20)
    service.copy_secret("same-text")
    service._timer.stop()
    service._clear_if_unchanged()
    assert fake_clipboard.text() == ""


def test_keeps_foreign_clipboard_content(qapp, fake_clipboard, monkeypatch):
    readings = iter([10, 11])
    monkeypatch.setattr(clipboard_module, "_clipboard_sequence", lambda: next(readings))
    service = ClipboardService(20)
    service.copy_secret("ours")
    service._timer.stop()
    fake_clipboard.setText("someone else")
    service._clear_if_unchanged()
    assert fake_clipboard.text() == "someone else"


def test_falls_back_to_empty_write_when_clear_is_ignored(
    qapp, fake_clipboard, monkeypatch
):
    monkeypatch.setattr(clipboard_module, "_clipboard_sequence", lambda: 42)
    fake_clipboard.clear_works = False
    service = ClipboardService(20)
    service.copy_secret("secret-value")
    service._timer.stop()
    service._clear_if_unchanged()
    assert fake_clipboard.text() == ""
    assert fake_clipboard.clear_calls == 1


def test_clear_now_emits_cleared_signal(qapp, fake_clipboard, monkeypatch):
    monkeypatch.setattr(clipboard_module, "_clipboard_sequence", lambda: 42)
    service = ClipboardService(20)
    service.copy_secret("secret-value")
    emitted = []
    service.cleared.connect(lambda: emitted.append(True))
    service.clear_now()
    assert fake_clipboard.text() == ""
    assert emitted == [True]


def test_native_copy_is_used_when_available(qapp, fake_clipboard, monkeypatch):
    copied = []
    monkeypatch.setattr(
        clipboard_module, "_native_copy", lambda text: copied.append(text) or True
    )
    service = ClipboardService(20)
    service.copy_secret("secret-value")
    assert copied == ["secret-value"]
    assert fake_clipboard.value == ""


def test_native_clear_is_used_when_available(qapp, fake_clipboard, monkeypatch):
    def native_copy(text):
        fake_clipboard.setText(text)
        return True

    cleared = []
    monkeypatch.setattr(clipboard_module, "_native_copy", native_copy)
    monkeypatch.setattr(clipboard_module, "_native_clear", lambda: cleared.append(True) or True)
    service = ClipboardService(20)
    service.copy_secret("secret-value")
    emitted = []
    service.cleared.connect(lambda: emitted.append(True))
    service.clear_now()
    assert cleared == [True]
    assert emitted == [True]
    assert fake_clipboard.clear_calls == 0


def test_history_formats_are_written_as_zero():
    user32, kernel32 = FakeUser32(), FakeKernel32()
    clipboard_module._mark_private(user32, kernel32)
    payloads = {user32.names[fmt]: data for fmt, data in user32.written.items()}
    assert set(payloads) == set(clipboard_module._HISTORY_FORMATS)
    assert all(data == b"\x00\x00\x00\x00" for data in payloads.values())
