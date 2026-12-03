"""CipherBox application entry point.

Run with:
    .venv/Scripts/python.exe main.py

Use --vault to point at a different database file (useful for development).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from app import APP_NAME, APP_VERSION, ORGANIZATION
from app.core.vault import VaultService
from app.db.database import Database
from app.paths import default_vault_path
from app.ui.components import icons
from app.ui.main_window import MainWindow
from app.ui.settings_store import load_settings
from app.ui.theme import apply_theme, resolve_theme


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CipherBox encrypted password vault")
    parser.add_argument(
        "--vault",
        type=Path,
        default=None,
        help="Path to the vault database (defaults to the CipherBox folder in APPDATA).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args((argv if argv is not None else sys.argv)[1:])

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(ORGANIZATION)
    app.setStyle("Fusion")
    app.setWindowIcon(icons.app_icon())

    database = Database(args.vault or default_vault_path())
    vault = VaultService(database)
    settings = load_settings(database)
    apply_theme(app, resolve_theme(settings.theme))

    window = MainWindow(vault, settings)
    window.show()
    return app.exec()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # last-resort startup error, never includes secrets
        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(
            None,
            "CipherBox could not start",
            f"An unexpected error occurred while starting CipherBox:\n\n{exc}",
        )
        raise
