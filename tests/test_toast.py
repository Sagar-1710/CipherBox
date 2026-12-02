"""Toast lifecycle: auto-dismiss, close control, hover pause and stack limits."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def qapp():
    Widgets = pytest.importorskip("PySide6.QtWidgets")
    app = Widgets.QApplication.instance() or Widgets.QApplication([])
    yield app


@pytest.fixture()
def host(qapp):
    from PySide6.QtWidgets import QWidget

    parent = QWidget()
    parent.resize(460, 320)
    parent.show()
    yield parent
    parent.close()


def _toast(host):
    from app.ui.components.toast import Toast

    return Toast(host)


def _wait(app, ms: int) -> None:
    from PySide6.QtTest import QTest

    QTest.qWait(ms)


def test_toast_shows_and_auto_dismisses(qapp, host):
    toast = _toast(host)
    toast.show_message("Saved", "success", duration_ms=60)
    assert toast.active_count == 1
    assert toast.isVisible()
    _wait(qapp, 500)
    assert toast.active_count == 0


def test_close_button_dismisses(qapp, host):
    toast = _toast(host)
    toast.show_message("Close me", "info", duration_ms=5000)
    card = toast._cards[0]
    card._close.click()
    assert toast.active_count == 0
    _wait(qapp, 300)


def test_hover_pauses_and_resumes_timer(qapp, host):
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication

    toast = _toast(host)
    toast.show_message("Hover me", "success", duration_ms=80)
    card = toast._cards[0]
    QApplication.sendEvent(card, QEvent(QEvent.Enter))
    _wait(qapp, 300)
    assert toast.active_count == 1
    QApplication.sendEvent(card, QEvent(QEvent.Leave))
    _wait(qapp, 500)
    assert toast.active_count == 0


def test_stack_is_limited_and_oldest_leaves_first(qapp, host):
    toast = _toast(host)
    for index in range(4):
        toast.show_message(f"Message {index}", "info", duration_ms=5000)
    assert toast.active_count == 3
    assert toast._cards[0]._text.text() == "Message 1"


def test_same_message_replaces_instead_of_stacking(qapp, host):
    toast = _toast(host)
    toast.show_message("Entry updated.", "success", duration_ms=5000)
    toast.show_message("Entry updated.", "success", duration_ms=5000)
    assert toast.active_count == 1


def test_progress_toast_closes_when_bar_ends(qapp, host):
    toast = _toast(host)
    toast.show_message("Password copied", "success", progress_ms=120)
    card = toast._cards[0]
    assert card.progress_visible
    _wait(qapp, 500)
    assert toast.active_count == 0
