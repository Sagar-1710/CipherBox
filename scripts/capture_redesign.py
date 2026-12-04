"""Capture the redesign screens in both themes.

Creates throwaway vaults under the system temp folder, never touches the real
vault, and only reads widgets it built. Run:

    .venv/Scripts/python.exe scripts/capture_redesign.py
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app import APP_VERSION
from app.core import totp
from app.core.vault import VaultService
from app.db.database import Database
from app.db.models import VaultSettings
from app.ui.main_window import MainWindow
from app.ui.screens.settings import SettingsDialog
from app.ui.screens.security_report import SecurityReportDialog
from app.ui.theme import apply_theme

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "redesign"
OUT.mkdir(parents=True, exist_ok=True)


def seed_vault(vault: VaultService) -> None:
    entries = [
        ("GitHub", "alin@work.dev", "StrongPassword!99#2026", "Work", "https://github.com"),
        ("Figma", "alin@work.dev", "FigmaTeam2024!", "Work", "https://figma.com"),
        ("Wise", "alin@personal.com", "wise2024", "Banking", "https://wise.com"),
        ("Fastmail", "alin@personal.com", "FigmaTeam2024!", "Email", "https://fastmail.com"),
        ("Airbnb", "alin@personal.com", "TripPlanner#77xLong", "Other", "https://airbnb.com"),
        ("Home Wi-Fi", "home", "CorrectHorseBattery9!", "Other", "",),
    ]
    for site, user, password, category, url in entries:
        vault.add_entry(
            site=site,
            username=user,
            password=password,
            category=category,
            url=url,
            notes="Recovery answers are in the paper notebook." if site == "Wise" else "",
            totp_secret=totp.generate_secret() if site == "GitHub" else "",
        )


def capture(widget, name: str) -> None:
    QTest.qWait(180)
    path = OUT / f"{name}.png"
    widget.grab().save(str(path))
    print("wrote", path.relative_to(ROOT))


def set_theme(app: QApplication, window: MainWindow, name: str) -> None:
    apply_theme(app, name)
    window.title_bar.refresh_icon()
    window.create_screen.refresh_theme()
    window.vault_screen.refresh_theme()
    window.unlock_screen.update()
    app.processEvents()


def main() -> int:
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "0")
    app = QApplication(sys.argv)
    app.setApplicationName("CipherBox")
    app.setApplicationVersion(APP_VERSION)

    temp = Path(tempfile.mkdtemp(prefix="cipherbox-capture-"))
    db = Database(temp / "main.db")
    vault = VaultService(db)
    vault.create_vault("CapturePass123!")
    seed_vault(vault)

    settings = VaultSettings(theme="light")
    window = MainWindow(vault, settings)
    window.resize(1200, 760)
    window.show()
    # Keep the splash from routing the stack while screens are captured.
    window.splash._load.stop()
    try:
        window.splash.finished.disconnect()
    except (RuntimeError, TypeError):
        pass
    QTest.qWait(250)

    def show_vault() -> None:
        window.vault_screen.reload()
        window.stack.setCurrentWidget(window.vault_screen)
        QTest.qWait(120)

    for theme in ("light", "dark"):
        set_theme(app, window, theme)
        settings.theme = theme

        show_vault()
        github = next(entry for entry in vault.entries() if entry.site == "GitHub")
        window.vault_screen._select_entry(github.id or 0)
        QTest.qWait(80)
        capture(window, f"{theme}-main")

        # Hover reveals the row text actions.
        QApplication.sendEvent(window.vault_screen._password_row, QEvent(QEvent.Enter))
        QTest.qWait(60)
        capture(window, f"{theme}-detail-hover")
        QApplication.sendEvent(window.vault_screen._password_row, QEvent(QEvent.Leave))

        # Add/edit side panel
        window.vault_screen.new_entry()
        capture(window, f"{theme}-add-entry")
        if window.vault_screen._drawer is not None:
            window.vault_screen._drawer.close_drawer()
            QTest.qWait(260)

        # Create vault
        window.create_screen.reset()
        window.stack.setCurrentWidget(window.create_screen)
        QTest.qWait(80)
        capture(window, f"{theme}-create-vault")

        # Unlock
        window.show_unlock("Vault locked. Your encryption key was cleared.")
        QTest.qWait(80)
        capture(window, f"{theme}-unlock")

        # 2FA setup on a throwaway vault, in its own window so the code is
        # verified against the vault that created it.
        setup_db = Database(temp / f"setup-{theme}.db")
        setup_vault = VaultService(setup_db)
        creation = setup_vault.create_vault("CapturePass123!")
        setup_window = MainWindow(setup_vault, settings)
        setup_window.resize(1200, 760)
        setup_window.show()
        setup_window.splash._load.stop()
        try:
            setup_window.splash.finished.disconnect()
        except (RuntimeError, TypeError):
            pass
        setup_window.totp_screen.start(creation)
        setup_window.stack.setCurrentWidget(setup_window.totp_screen)
        QTest.qWait(120)
        capture(setup_window, f"{theme}-2fa-scan")
        code = totp.current_code(creation.totp_secret)
        setup_window.totp_screen.otp._fill_from(0, code)
        setup_window.totp_screen._verify()
        QTest.qWait(120)
        capture(setup_window, f"{theme}-2fa-recovery")
        setup_window.close()
        setup_db.close()

        # Settings dialog
        dialog = SettingsDialog(vault, settings, window)
        dialog.show()
        QTest.qWait(160)
        capture(dialog._card, f"{theme}-settings")
        dialog.close()
        QTest.qWait(60)

        # Security report
        report = SecurityReportDialog(vault, window)
        report.show()
        QTest.qWait(160)
        report._card.grab().save(str(OUT / f"{theme}-security-report.png"))
        print("wrote", (OUT / f"{theme}-security-report.png").relative_to(ROOT))
        report.close()
        QTest.qWait(60)

        show_vault()
        window.vault_screen._notify("Entry saved", "success")
        QTest.qWait(200)
        capture(window, f"{theme}-toast")
        QTest.qWait(3200)

    window.close()
    db.close()
    print("temp folder:", temp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
