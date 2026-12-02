"""Theme application: palette, global font, stylesheet and icon recolouring."""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from app.ui.theme.colors import (
    DARK,
    LIGHT,
    Palette,
    get_palette,
    palette,
    set_theme,
)
from app.ui.theme.stylesheet import make_stylesheet

FONT_FAMILIES = ["Inter", "Segoe UI Variable", "Segoe UI", "Arial"]


def app_font() -> QFont:
    """Inter when installed, otherwise the Windows 11 system font."""
    font = QFont()
    font.setFamilies(FONT_FAMILIES)
    font.setPixelSize(14)
    # Grayscale antialiasing keeps text free of ClearType colour fringes,
    # which would otherwise introduce blue pixels into screenshots.
    font.setStyleStrategy(QFont.PreferAntialias | QFont.NoSubpixelAntialias)
    return font


def apply_theme(app: QApplication, name: str) -> Palette:
    """Switch theme and repaint every widget, including recoloured icons."""
    active = set_theme(name)
    app.setFont(app_font())
    app.setStyleSheet(make_stylesheet(active))

    # Imported here to avoid a circular import with colors.palette().
    from app.ui.components import icons

    icons.clear_cache()
    icons.refresh_all()
    return active


__all__ = [
    "DARK",
    "LIGHT",
    "Palette",
    "apply_theme",
    "app_font",
    "get_palette",
    "make_stylesheet",
    "palette",
    "set_theme",
]
