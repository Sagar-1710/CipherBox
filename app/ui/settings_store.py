"""Persist non-secret user preferences in the settings table."""

from __future__ import annotations

from app.db.database import Database
from app.db.models import VaultSettings

_KEYS = {
    "auto_lock_minutes": "auto_lock_minutes",
    "clipboard_seconds": "clipboard_seconds",
    "lock_on_minimize": "lock_on_minimize",
    "theme": "theme",
    "show_passwords": "show_passwords",
}


def _as_int(value: str | None, default: int) -> int:
    try:
        return int(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def load_settings(db: Database) -> VaultSettings:
    return VaultSettings(
        auto_lock_minutes=_as_int(db.get_setting("auto_lock_minutes"), 5),
        clipboard_seconds=_as_int(db.get_setting("clipboard_seconds"), 20),
        lock_on_minimize=db.get_setting("lock_on_minimize", "0") == "1",
        theme=db.get_setting("theme", "system") or "system",
        show_passwords=db.get_setting("show_passwords", "0") == "1",
    )


def save_settings(db: Database, settings: VaultSettings) -> None:
    db.set_setting("auto_lock_minutes", str(settings.auto_lock_minutes))
    db.set_setting("clipboard_seconds", str(settings.clipboard_seconds))
    db.set_setting("lock_on_minimize", "1" if settings.lock_on_minimize else "0")
    db.set_setting("theme", settings.theme)
    db.set_setting("show_passwords", "1" if settings.show_passwords else "0")
