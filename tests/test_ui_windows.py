"""Regression tests ensuring child UI widgets never flash as top-level windows."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QApplication, QWidget

from app.core.vault import VaultService
from app.db.database import Database
from app.db.models import Entry
from app.services.clipboard import ClipboardService
from app.ui.components.empty_state import EmptyState
from app.ui.components.entry_row import EntryCard
from app.ui.screens.main import VaultScreen


class _WindowShowSpy(QObject):
    def __init__(self) -> None:
        super().__init__()
        self.shown_windows: list[str] = []

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt naming
        if (
            isinstance(obj, QWidget)
            and event.type() == QEvent.Show
            and obj.isWindow()
        ):
            self.shown_windows.append(type(obj).__name__)
        return False


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_entry_card_does_not_show_child_as_window():
    app = _app()
    spy = _WindowShowSpy()
    app.installEventFilter(spy)
    try:
        entry = Entry(
            id=1,
            site="Example",
            username="user",
            password="StrongPassword!99",
            url="",
            notes="",
            category="General",
            totp_secret="",
            favorite=True,
        )
        card = EntryCard(entry, selected=True)
        assert spy.shown_windows == []
        card.deleteLater()
    finally:
        app.removeEventFilter(spy)


def test_empty_state_does_not_show_buttons_as_windows():
    app = _app()
    spy = _WindowShowSpy()
    app.installEventFilter(spy)
    try:
        state = EmptyState(
            "empty-vault",
            "Title",
            "Subtitle",
            "Primary",
            "plus",
            "Secondary",
        )
        assert spy.shown_windows == []
        state.deleteLater()
    finally:
        app.removeEventFilter(spy)


def test_vault_screen_search_and_category_click_spawn_no_windows(tmp_path):
    app = _app()
    spy = _WindowShowSpy()
    app.installEventFilter(spy)
    db = Database(tmp_path / "vault.db")
    try:
        vault = VaultService(db)
        vault.create_vault("MasterPass123!")
        vault.add_entry(
            site="avhajvxchvcyjvac",
            username="czbcjhbdjbcjzdmv",
            password="StrongPassword!99",
            category="General",
            favorite=True,
        )
        vault.add_entry(
            site="jagdjagd",
            username="asytafctujfac",
            password="StrongPassword!99",
            category="General",
            favorite=False,
        )
        clipboard = ClipboardService(30)
        screen = VaultScreen(vault, clipboard, lambda *args, **kwargs: None)
        screen.reload()
        screen.search.setText("a")
        screen._category_items["General"].click()
        assert spy.shown_windows == []
        screen.deleteLater()
    finally:
        app.removeEventFilter(spy)
        db.close()
