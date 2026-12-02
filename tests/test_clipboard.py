"""Tests for clipboard auto-clear ownership detection."""

import os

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
    return fake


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
