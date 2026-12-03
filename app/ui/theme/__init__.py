"""Theme application: bundled fonts, palette, stylesheet and icon tinting."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from app.resources import resource_path
from app.ui.theme.colors import (
    DARK,
    LIGHT,
    Palette,
    get_palette,
    palette,
    set_theme,
)
from app.ui.theme.stylesheet import make_stylesheet
from app.ui.theme.tokens import MONO_STACK, SERIF_STACK, TYPE, UI_STACK

_loaded = False


def load_fonts() -> None:
    """Register the bundled OFL fonts once per process."""
    global _loaded
    if _loaded:
        return
    folder = resource_path("assets", "fonts")
    for name in ("Newsreader.ttf", "Inter.ttf", "JetBrainsMono.ttf"):
        path: Path = folder / name
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))
    _loaded = True


def _font(stack: tuple[str, ...], size: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    font = QFont()
    font.setFamilies(list(stack))
    font.setPixelSize(size)
    font.setWeight(weight)
    # Grayscale antialiasing keeps screenshots free of colour fringes.
    font.setStyleStrategy(QFont.PreferAntialias | QFont.NoSubpixelAntialias)
    return font


def ui_font(size: int = TYPE["body"], weight: QFont.Weight = QFont.Normal) -> QFont:
    return _font(UI_STACK, size, weight)


def serif_font(size: int = TYPE["title"], weight: QFont.Weight = QFont.Normal) -> QFont:
    return _font(SERIF_STACK, size, weight)


def mono_font(size: int = TYPE["mono"], weight: QFont.Weight = QFont.Normal) -> QFont:
    return _font(MONO_STACK, size, weight)


def app_font() -> QFont:
    # 13 px Inter reads as the specified 13.5 px body at 100 percent scaling.
    return ui_font(13)


def resolve_theme(name: str) -> str:
    """Resolve "system" to the Windows colour scheme (default light)."""
    if name in ("light", "dark"):
        return name
    app = QApplication.instance()
    if app is None:
        return "light"
    try:
        from PySide6.QtCore import Qt

        scheme = app.styleHints().colorScheme()
        return "dark" if scheme == Qt.ColorScheme.Dark else "light"
    except Exception:
        return "light"


def apply_theme(app: QApplication, name: str) -> Palette:
    """Switch theme and repaint every widget, including recoloured icons."""
    load_fonts()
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
    "load_fonts",
    "make_stylesheet",
    "mono_font",
    "palette",
    "resolve_theme",
    "serif_font",
    "set_theme",
    "ui_font",
]
