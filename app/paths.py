"""Filesystem locations used by CipherBox."""

from __future__ import annotations

import os
from pathlib import Path

from app import APP_NAME


def app_data_dir() -> Path:
    """Return the per-user directory that holds the vault database."""
    base = os.environ.get("APPDATA")
    if base:
        path = Path(base) / APP_NAME
    else:
        path = Path.home() / f".{APP_NAME.lower()}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def default_vault_path() -> Path:
    """Default location of the encrypted SQLite vault."""
    return app_data_dir() / "cipherbox.db"


def log_dir() -> Path:
    """Directory reserved for diagnostics. CipherBox never logs secrets."""
    path = app_data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path
