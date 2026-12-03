"""Application window: aurora background, screen routing, auto-lock and clipboard."""

from __future__ import annotations

import ctypes
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    QPoint,
    QPropertyAnimation,
    Qt,
    QTimer,
)
from PySide6.QtGui import QCloseEvent, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QGraphicsOpacityEffect,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.vault import VaultService
from app.db.models import VaultSettings
from app.services.autolock import AutoLock
from app.services.clipboard import ClipboardService
from app.ui.components import icons
from app.ui.components.dialogs import confirm
from app.ui.components.title_bar import TitleBar
from app.ui.components.toast import Toast
from app.ui.screens.create_vault import CreateVaultScreen, TotpSetupScreen
from app.ui.screens.main import VaultScreen
from app.ui.screens.settings import SettingsDialog
from app.ui.screens.splash import SplashScreen
from app.ui.screens.unlock import UnlockScreen
from app.ui.settings_store import load_settings
from app.ui.theme import apply_theme, resolve_theme
from app.ui.theme.motion import duration, reduce_motion
from app.ui.theme.tokens import WINDOW

WM_NCHITTEST = 0x0084
RESIZE_BORDER = 6


def _physical_to_logical(x: int, y: int, ratio: float) -> tuple[int, int]:
    """Convert Windows physical screen pixels to Qt logical coordinates."""
    ratio = ratio or 1.0
    return round(x / ratio), round(y / ratio)


class MainWindow(QMainWindow):
    """Frameless CipherBox window with a custom title bar."""

    def __init__(self, vault: VaultService, settings: VaultSettings) -> None:
        super().__init__()
        self.vault = vault
        self.settings = settings
        self._settings_dialog: SettingsDialog | None = None
        self._fade_animation: QParallelAnimationGroup | None = None
        self._rounded_applied = False

        self.setWindowTitle("CipherBox")
        self.setWindowIcon(icons.app_icon())
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setMinimumSize(WINDOW["min_width"], WINDOW["min_height"])
        self.resize(WINDOW["default_width"], WINDOW["default_height"])

        central = QWidget()
        central.setObjectName("ContentRoot")
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setCentralWidget(central)

        self.title_bar = TitleBar(self)
        layout.addWidget(self.title_bar)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)

        self.clipboard = ClipboardService(settings.clipboard_seconds, self)
        self.autolock = AutoLock(settings.auto_lock_minutes, self)
        self.toast = Toast(central)

        self.splash = SplashScreen()
        self.create_screen = CreateVaultScreen(vault)
        self.totp_screen = TotpSetupScreen(vault, self.clipboard)
        self.unlock_screen = UnlockScreen(vault)
        self.vault_screen = VaultScreen(vault, self.clipboard, self.notify)
        for page in (
            self.splash,
            self.create_screen,
            self.totp_screen,
            self.unlock_screen,
            self.vault_screen,
        ):
            self.stack.addWidget(page)

        self.splash.finished.connect(self._route_start)
        self.create_screen.vault_created.connect(self._on_vault_created)
        self.totp_screen.finished.connect(self._show_vault)
        self.unlock_screen.unlocked.connect(self._on_unlocked)
        self.vault_screen.lock_requested.connect(
            lambda: self.lock_vault("Vault locked. Your encryption key was cleared.")
        )
        self.vault_screen.settings_requested.connect(self._open_settings)
        self.vault_screen.import_requested.connect(self._import_backup)
        self.autolock.lock_requested.connect(
            lambda: self.lock_vault("Locked automatically after inactivity.")
        )

        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        self._install_shortcuts()

        self.stack.setCurrentWidget(self.splash)
        QTimer.singleShot(120, self.splash.start)

    # ---------------------------------------------------------- navigation
    def _show_page(self, page) -> None:
        if self.stack.currentWidget() is page:
            return
        self.stack.setCurrentWidget(page)
        if reduce_motion():
            return
        effect = QGraphicsOpacityEffect(page)
        effect.setOpacity(0.0)
        page.setGraphicsEffect(effect)
        fade = QPropertyAnimation(effect, b"opacity", self)
        fade.setDuration(duration("normal"))
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)

        def finish() -> None:
            page.setGraphicsEffect(None)
            self._fade_animation = None

        fade.finished.connect(finish)
        fade.start()
        self._fade_animation = fade

    def _route_start(self) -> None:
        if self.vault.has_vault():
            self.show_unlock()
        else:
            self.create_screen.reset()
            self._show_page(self.create_screen)

    def show_unlock(self, message: str | None = None) -> None:
        self.unlock_screen.reset(message)
        self._show_page(self.unlock_screen)

    def _on_vault_created(self, creation) -> None:
        self.totp_screen.start(creation)
        self._show_page(self.totp_screen)

    def _show_vault(self) -> None:
        self.vault_screen.reload()
        self.autolock.start()
        self._show_page(self.vault_screen)

    def _on_unlocked(self, result) -> None:
        if result.used_recovery_code:
            self.notify(
                f"Recovery code accepted. {result.remaining_recovery_codes} codes remaining.",
                "warning",
            )
        self._show_vault()

    def lock_vault(self, reason: str = "Vault locked.") -> None:
        if not self.vault.is_unlocked:
            return
        self.autolock.stop()
        self.clipboard.clear_now()
        self.vault.lock()
        self.vault_screen.reset_state()
        self.show_unlock(reason)

    # ------------------------------------------------------------ settings
    def _open_settings(self) -> None:
        if not self.vault.is_unlocked or self._settings_dialog is not None:
            self.vault_screen.sync_nav_state()
            return
        dialog = SettingsDialog(self.vault, self.settings, self)
        self._settings_dialog = dialog
        dialog.theme_changed.connect(self._apply_theme)
        dialog.settings_changed.connect(self._apply_settings)
        dialog.export_requested.connect(self._export_backup)
        dialog.import_requested.connect(self._import_backup)
        dialog.password_changed.connect(
            lambda: self.notify("Master password changed. Entries re-encrypted.", "success")
        )
        dialog.exec()
        self._settings_dialog = None
        self.vault_screen.sync_nav_state()

    def _apply_theme(self, name: str) -> None:
        app = QApplication.instance()
        if app is None:
            return
        overlay: QLabel | None = None
        if not reduce_motion():
            # Cross-fade: freeze the current look, restyle beneath it, fade out.
            overlay = QLabel(self.centralWidget())
            overlay.setPixmap(self.centralWidget().grab())
            overlay.setGeometry(self.centralWidget().rect())
            overlay.show()
            overlay.raise_()

        apply_theme(app, resolve_theme(name))
        self.title_bar.refresh_icon()
        self.title_bar.sync_maximize()
        self.splash.refresh_theme()
        self.create_screen.refresh_theme()
        self.unlock_screen.update()
        self.vault_screen.refresh_theme()

        if overlay is not None:
            effect = QGraphicsOpacityEffect(overlay)
            effect.setOpacity(1.0)
            overlay.setGraphicsEffect(effect)
            fade = QPropertyAnimation(effect, b"opacity", self)
            fade.setDuration(duration("panel"))
            fade.setStartValue(1.0)
            fade.setEndValue(0.0)
            fade.finished.connect(overlay.deleteLater)
            fade.start()
            self._theme_fade = fade

    def _apply_settings(self) -> None:
        self.settings = load_settings(self.vault.db)
        self.autolock.set_timeout(self.settings.auto_lock_minutes)
        self.clipboard.set_timeout(self.settings.clipboard_seconds)

    # -------------------------------------------------------------- backup
    def _export_backup(self) -> None:
        default = Path.home() / f"CipherBox-backup-{datetime.now():%Y%m%d-%H%M}.cbx"
        parent = self._settings_dialog or self
        path, _ = QFileDialog.getSaveFileName(
            parent,
            "Export encrypted backup",
            str(default),
            "CipherBox backup (*.cbx)",
        )
        if not path:
            return
        try:
            written = self.vault.export_backup(path)
        except Exception as exc:
            self.notify(f"Backup failed: {exc}", "danger")
            return
        self.notify(f"Encrypted backup saved: {written.name}", "success")

    def _import_backup(self) -> None:
        # The settings dialog closes itself before requesting the import.
        self._settings_dialog = None
        parent = self
        path, _ = QFileDialog.getOpenFileName(
            parent,
            "Import encrypted backup",
            str(Path.home()),
            "CipherBox backup (*.cbx);;All files (*)",
        )
        if not path:
            return
        if not confirm(
            parent,
            "Replace this vault?",
            "Importing a backup replaces every entry currently in CipherBox. "
            "You will need the master password and authenticator from the backup.",
            confirm_text="Choose backup and replace",
        ):
            return

        self.autolock.stop()
        self.clipboard.clear_now()
        self.vault.lock()
        self.vault_screen.reset_state()
        try:
            count = self.vault.import_backup(path)
        except Exception as exc:
            self.show_unlock(f"Could not import the backup: {exc}")
            return
        self.show_unlock(
            f"Imported {count} encrypted entries. "
            "Unlock with the master password that belongs to this backup."
        )

    # ------------------------------------------------------------- helpers
    def notify(self, text: str, kind: str = "success", progress_ms: int | None = None) -> None:
        self.toast.show_message(text, kind, progress_ms=progress_ms)

    def _install_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+N"), self, activated=self._shortcut_new)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._shortcut_search)
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self._shortcut_lock)

    def _vault_visible(self) -> bool:
        return self.vault.is_unlocked and self.stack.currentWidget() is self.vault_screen

    def _shortcut_new(self) -> None:
        if self._vault_visible():
            self.vault_screen.new_entry()

    def _shortcut_search(self) -> None:
        if self._vault_visible():
            self.vault_screen.focus_search()

    def _shortcut_lock(self) -> None:
        if self.vault.is_unlocked:
            self.lock_vault("Vault locked. Your encryption key was cleared.")

    # ------------------------------------------------------------- events
    def eventFilter(self, obj, event):  # noqa: N802 - Qt naming
        if self.vault.is_unlocked and event.type() in (
            QEvent.MouseButtonPress,
            QEvent.MouseMove,
            QEvent.KeyPress,
            QEvent.Wheel,
        ):
            self.autolock.reset()
        return super().eventFilter(obj, event)

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt naming
        if (
            event.type() == QEvent.WindowStateChange
            and self.isMinimized()
            and self.settings.lock_on_minimize
            and self.vault.is_unlocked
        ):
            QTimer.singleShot(
                0,
                lambda: self.lock_vault(
                    "Vault locked because the window was minimized."
                ),
            )
        super().changeEvent(event)

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        self.toast.reposition()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().showEvent(event)
        if not self._rounded_applied:
            self._rounded_applied = True
            self._center_on_screen()
            self._apply_dwm_rounding()

    def _center_on_screen(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        x = available.x() + (available.width() - self.width()) // 2
        y = available.y() + (available.height() - self.height()) // 2
        self.move(max(available.x(), x), max(available.y(), y))

    def _apply_dwm_rounding(self) -> None:
        if sys.platform != "win32":
            return
        try:
            preference = ctypes.c_int(2)  # DWMWCP_ROUND
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                int(self.winId()), 33, ctypes.byref(preference), ctypes.sizeof(preference)
            )
        except Exception:
            pass

    def nativeEvent(self, event_type, message):  # noqa: N802 - Qt naming
        """Enable native resizing for the frameless window on Windows.

        Windows reports the cursor in physical pixels while Qt geometry uses
        device-independent pixels. Dividing by the window's device pixel ratio
        keeps the resize bands on the real window edges at any display scaling;
        without it the bands shift inwards and cover buttons.
        """
        if sys.platform == "win32" and not self.isMaximized() and not self.isFullScreen():
            try:
                from ctypes import wintypes

                msg = wintypes.MSG.from_address(int(message))
                if msg.message == WM_NCHITTEST:
                    x = ctypes.c_short(msg.lParam & 0xFFFF).value
                    y = ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value
                    logical_x, logical_y = _physical_to_logical(
                        x, y, self.devicePixelRatioF()
                    )
                    pos = self.mapFromGlobal(QPoint(logical_x, logical_y))
                    left = pos.x() < RESIZE_BORDER
                    right = pos.x() >= self.width() - RESIZE_BORDER
                    top = pos.y() < RESIZE_BORDER
                    bottom = pos.y() >= self.height() - RESIZE_BORDER
                    if top and left:
                        return True, 13
                    if top and right:
                        return True, 14
                    if bottom and left:
                        return True, 16
                    if bottom and right:
                        return True, 17
                    if left:
                        return True, 10
                    if right:
                        return True, 11
                    if top:
                        return True, 12
                    if bottom:
                        return True, 15
            except Exception:
                pass
        return super().nativeEvent(event_type, message)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt naming
        self.autolock.stop()
        self.clipboard.clear_now()
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        try:
            self.vault.close()
        finally:
            event.accept()
