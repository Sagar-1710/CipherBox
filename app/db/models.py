"""Data models shared by the database and UI layers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

DEFAULT_CATEGORY = "General"


@dataclass
class Entry:
    """A decrypted vault entry. Exists in memory only while unlocked."""

    site: str = ""
    username: str = ""
    password: str = ""
    url: str = ""
    notes: str = ""
    totp_secret: str = ""
    category: str = DEFAULT_CATEGORY
    favorite: bool = False
    id: int | None = None
    created_at: str | None = None
    updated_at: str | None = None

    def to_payload(self) -> dict[str, Any]:
        """Fields that get encrypted. Database ids and timestamps are metadata."""
        return {
            "site": self.site,
            "username": self.username,
            "password": self.password,
            "url": self.url,
            "notes": self.notes,
            "totp_secret": self.totp_secret,
            "category": self.category or DEFAULT_CATEGORY,
            "favorite": bool(self.favorite),
        }

    @classmethod
    def from_payload(
        cls,
        payload: dict[str, Any],
        entry_id: int | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
    ) -> "Entry":
        return cls(
            site=str(payload.get("site", "")),
            username=str(payload.get("username", "")),
            password=str(payload.get("password", "")),
            url=str(payload.get("url", "")),
            notes=str(payload.get("notes", "")),
            totp_secret=str(payload.get("totp_secret", "")),
            category=str(payload.get("category") or DEFAULT_CATEGORY),
            favorite=bool(payload.get("favorite", False)),
            id=entry_id,
            created_at=created_at,
            updated_at=updated_at,
        )

    @property
    def initial(self) -> str:
        """First letter used by the avatar in the entry list."""
        source = self.site.strip() or self.username.strip() or "?"
        return source[0].upper()

    def matches(self, query: str) -> bool:
        """Case-insensitive search across the useful text fields."""
        needle = query.strip().casefold()
        if not needle:
            return True
        haystack = " ".join(
            (self.site, self.username, self.url, self.notes, self.category)
        ).casefold()
        return needle in haystack


@dataclass
class VaultSettings:
    """Non-secret user preferences."""

    auto_lock_minutes: int = 5
    clipboard_seconds: int = 20
    lock_on_minimize: bool = False
    theme: str = "dark"
    show_passwords: bool = False
    extra: dict[str, str] = field(default_factory=dict)
