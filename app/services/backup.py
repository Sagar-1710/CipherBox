"""Export and import of encrypted vault backups.

A backup is a JSON file containing the same ciphertext that lives in SQLite
plus a checksum. It remains protected by the vault's master password and is
useless without it.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.db.database import META_RECOVERY_CODES, META_SALT, META_VERIFY_TOKEN, Database

BACKUP_APP = "CipherBox"
BACKUP_FORMAT = "cipherbox-encrypted-backup"
BACKUP_VERSION = 1
BACKUP_EXTENSION = ".cbx"


class BackupError(Exception):
    """Raised when a backup is unreadable, corrupt or from another app."""


def _b64_encode(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def _b64_decode(value: str) -> bytes:
    try:
        return base64.b64decode(value.encode("ascii"), validate=True)
    except (ValueError, TypeError) as exc:
        raise BackupError("Backup contains invalid encoded data.") from exc


def _checksum(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _encode_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    return {
        "meta": {key: _b64_encode(value) for key, value in snapshot["meta"].items()},
        "entries": [
            {
                "id": entry["id"],
                "nonce": _b64_encode(entry["nonce"]),
                "ciphertext": _b64_encode(entry["ciphertext"]),
                "created_at": entry["created_at"],
                "updated_at": entry["updated_at"],
            }
            for entry in snapshot["entries"]
        ],
        "settings": snapshot.get("settings", {}),
    }


def _decode_snapshot(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise BackupError("Backup payload is invalid.")
    try:
        meta = {str(key): _b64_decode(value) for key, value in payload["meta"].items()}
        entries = [
            {
                "id": int(entry["id"]),
                "nonce": _b64_decode(entry["nonce"]),
                "ciphertext": _b64_decode(entry["ciphertext"]),
                "created_at": str(entry["created_at"]),
                "updated_at": str(entry["updated_at"]),
            }
            for entry in payload.get("entries", [])
        ]
        settings = {str(k): str(v) for k, v in payload.get("settings", {}).items()}
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        raise BackupError("Backup structure is invalid.") from exc

    for required in (META_SALT, META_VERIFY_TOKEN, META_RECOVERY_CODES):
        if required not in meta:
            raise BackupError("Backup is missing required vault data.")
    return {"meta": meta, "entries": entries, "settings": settings}


def export_backup(db: Database, path: str | Path) -> Path:
    """Write an encrypted backup file and return the path used."""
    destination = Path(path)
    if destination.suffix.lower() != BACKUP_EXTENSION:
        destination = destination.with_suffix(BACKUP_EXTENSION)
    destination.parent.mkdir(parents=True, exist_ok=True)

    payload = _encode_snapshot(db.snapshot())
    document = {
        "app": BACKUP_APP,
        "format": BACKUP_FORMAT,
        "version": BACKUP_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "payload": payload,
        "checksum": _checksum(payload),
    }

    # Write atomically so a crash cannot leave a half-written backup.
    handle, temp_name = tempfile.mkstemp(
        dir=str(destination.parent), prefix=".cipherbox-", suffix=".tmp"
    )
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(document, stream, indent=2)
        os.replace(temp_name, destination)
    except Exception:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
        raise
    return destination


def read_backup(path: str | Path) -> dict[str, Any]:
    """Read, validate and decode a backup without importing it."""
    source = Path(path)
    try:
        document = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BackupError("This file is not a valid CipherBox backup.") from exc

    if not isinstance(document, dict):
        raise BackupError("This file is not a valid CipherBox backup.")
    if document.get("format") != BACKUP_FORMAT:
        raise BackupError("This file is not a CipherBox backup.")
    if int(document.get("version", 0)) > BACKUP_VERSION:
        raise BackupError("This backup was created by a newer version of CipherBox.")

    payload = document.get("payload")
    if not isinstance(payload, dict):
        raise BackupError("Backup payload is missing.")
    if not isinstance(document.get("checksum"), str):
        raise BackupError("Backup checksum is missing.")
    if document["checksum"] != _checksum(payload):
        raise BackupError("Backup checksum mismatch: the file may be corrupted.")

    snapshot = _decode_snapshot(payload)
    snapshot["created_at"] = str(document.get("created_at", ""))
    return snapshot


def import_backup(db: Database, path: str | Path) -> dict[str, Any]:
    """Validate a backup and replace the current vault contents with it."""
    snapshot = read_backup(path)
    db.restore(snapshot)
    return {
        "entries": len(snapshot["entries"]),
        "created_at": snapshot.get("created_at", ""),
    }


def describe_backup(path: str | Path) -> str:
    """Human-readable summary for the import confirmation dialog."""
    snapshot = read_backup(path)
    return (
        f"{len(snapshot['entries'])} entries, "
        f"created {snapshot.get('created_at', 'unknown')}."
    )
