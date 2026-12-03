"""SQLite storage for the encrypted vault.

The database schema intentionally contains no plaintext secrets: the salt,
Argon2 parameters, the key verification token, the encrypted TOTP secret and
the encrypted entry payloads. Non-secret UI preferences live in ``settings``.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS entries (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    nonce      BLOB NOT NULL,
    ciphertext BLOB NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

META_VERSION = "version"
META_SALT = "salt"
META_KDF = "kdf"
META_VERIFY_TOKEN = "verify_token"
META_TOTP_SECRET = "totp_secret"
META_RECOVERY_CODES = "recovery_codes"


def utc_now() -> str:
    """ISO-8601 timestamp in UTC."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    """Small wrapper around a local SQLite file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # The unlock screen runs Argon2 and the read that follows on a worker
        # thread so the window keeps painting; one thread touches the vault at
        # a time and the UI is disabled while that happens.
        self._connection = sqlite3.connect(str(self.path), check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        # Autocommit single writes; explicit transactions are used for
        # multi-step operations such as re-keying the vault.
        self._connection.isolation_level = None
        self._connection.execute("PRAGMA journal_mode=WAL")
        self._connection.executescript(SCHEMA)
        self._connection.commit()

    # ------------------------------------------------------------------ meta
    def has_vault(self) -> bool:
        return self.get_meta(META_SALT) is not None

    def set_meta(self, key: str, value: bytes) -> None:
        self._connection.execute(
            "INSERT INTO meta(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, sqlite3.Binary(value)),
        )

    def get_meta(self, key: str) -> bytes | None:
        row = self._connection.execute(
            "SELECT value FROM meta WHERE key = ?", (key,)
        ).fetchone()
        if row is None:
            return None
        return bytes(row["value"])

    def set_meta_text(self, key: str, value: str) -> None:
        self.set_meta(key, value.encode("utf-8"))

    def get_meta_text(self, key: str) -> str | None:
        raw = self.get_meta(key)
        return raw.decode("utf-8") if raw is not None else None

    def all_meta(self) -> dict[str, bytes]:
        rows = self._connection.execute("SELECT key, value FROM meta").fetchall()
        return {row["key"]: bytes(row["value"]) for row in rows}

    # --------------------------------------------------------------- entries
    def insert_entry(self, nonce: bytes, ciphertext: bytes) -> int:
        timestamp = utc_now()
        cursor = self._connection.execute(
            "INSERT INTO entries(nonce, ciphertext, created_at, updated_at) "
            "VALUES(?, ?, ?, ?)",
            (sqlite3.Binary(nonce), sqlite3.Binary(ciphertext), timestamp, timestamp),
        )
        return int(cursor.lastrowid)

    def update_entry(self, entry_id: int, nonce: bytes, ciphertext: bytes) -> None:
        self._connection.execute(
            "UPDATE entries SET nonce = ?, ciphertext = ?, updated_at = ? WHERE id = ?",
            (sqlite3.Binary(nonce), sqlite3.Binary(ciphertext), utc_now(), entry_id),
        )

    def delete_entry(self, entry_id: int) -> None:
        self._connection.execute("DELETE FROM entries WHERE id = ?", (entry_id,))

    def get_entry_row(self, entry_id: int) -> sqlite3.Row | None:
        return self._connection.execute(
            "SELECT id, nonce, ciphertext, created_at, updated_at FROM entries WHERE id = ?",
            (entry_id,),
        ).fetchone()

    def list_entry_rows(self) -> list[sqlite3.Row]:
        return self._connection.execute(
            "SELECT id, nonce, ciphertext, created_at, updated_at FROM entries ORDER BY id"
        ).fetchall()

    def count_entries(self) -> int:
        row = self._connection.execute("SELECT COUNT(*) AS n FROM entries").fetchone()
        return int(row["n"])

    def clear_entries(self) -> None:
        self._connection.execute("DELETE FROM entries")

    # -------------------------------------------------------------- settings
    def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = self._connection.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row is not None else default

    def set_setting(self, key: str, value: str) -> None:
        self._connection.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    def all_settings(self) -> dict[str, str]:
        rows = self._connection.execute("SELECT key, value FROM settings").fetchall()
        return {row["key"]: row["value"] for row in rows}

    # ----------------------------------------------------------- transactions
    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Run several statements atomically (BEGIN / COMMIT / ROLLBACK)."""
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            yield self._connection
        except BaseException:
            self._connection.execute("ROLLBACK")
            raise
        else:
            self._connection.execute("COMMIT")

    # -------------------------------------------------------------- snapshot
    def snapshot(self) -> dict[str, Any]:
        """Return everything needed for an encrypted backup."""
        entries = [
            {
                "id": row["id"],
                "nonce": bytes(row["nonce"]),
                "ciphertext": bytes(row["ciphertext"]),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
            for row in self.list_entry_rows()
        ]
        return {
            "meta": self.all_meta(),
            "entries": entries,
            "settings": self.all_settings(),
        }

    def restore(self, snapshot: dict[str, Any]) -> None:
        """Replace the whole vault with a validated snapshot (used by import)."""
        with self.transaction() as connection:
            connection.execute("DELETE FROM meta")
            connection.execute("DELETE FROM entries")
            connection.execute("DELETE FROM settings")
            for key, value in snapshot.get("meta", {}).items():
                connection.execute(
                    "INSERT INTO meta(key, value) VALUES(?, ?)",
                    (key, sqlite3.Binary(value)),
                )
            for entry in snapshot.get("entries", []):
                connection.execute(
                    "INSERT INTO entries(id, nonce, ciphertext, created_at, updated_at) "
                    "VALUES(?, ?, ?, ?, ?)",
                    (
                        entry["id"],
                        sqlite3.Binary(entry["nonce"]),
                        sqlite3.Binary(entry["ciphertext"]),
                        entry["created_at"],
                        entry["updated_at"],
                    ),
                )
            for key, value in snapshot.get("settings", {}).items():
                connection.execute(
                    "INSERT INTO settings(key, value) VALUES(?, ?)",
                    (key, str(value)),
                )

    def close(self) -> None:
        self._connection.close()


def encode_json(data: Any) -> bytes:
    return json.dumps(data, separators=(",", ":")).encode("utf-8")


def decode_json(raw: bytes) -> Any:
    return json.loads(raw.decode("utf-8"))
