"""Load the outline SVG icons and tint them for the active theme."""

from __future__ import annotations

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from app.resources import icon_path, illustration_path, logo_path
from app.ui.theme.colors import palette

# The placeholder stroke colour in every generated icon file.
PLACEHOLDER = "#8A8175"

_cache: dict[tuple[str, str, int], QIcon] = {}
_pixmap_cache: dict[tuple[str, str, int], QPixmap] = {}
_logo_cache: dict[tuple[str, int], QPixmap] = {}
_illustration_cache: dict[tuple[str, int], QPixmap] = {}


def colored_svg(name: str, color: str) -> str:
    """Return an icon's SVG source with the theme colour applied."""
    return icon_path(name).read_text(encoding="utf-8").replace(PLACEHOLDER, color)


def pixmap(name: str, color: str, size: int = 18, dpr: float = 2.0) -> QPixmap:
    """Render an icon to a high-DPI pixmap."""
    key = (name, color, size)
    if key in _pixmap_cache:
        return _pixmap_cache[key]
    renderer = QSvgRenderer(QByteArray(colored_svg(name, color).encode("utf-8")))
    canvas = QPixmap(round(size * dpr), round(size * dpr))
    canvas.setDevicePixelRatio(dpr)
    canvas.fill(Qt.transparent)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    _pixmap_cache[key] = canvas
    return canvas


def icon(name: str, color: str | None = None, size: int = 18) -> QIcon:
    """Return a cached, theme-coloured QIcon."""
    color = color or palette().text
    key = (name, color, size)
    if key not in _cache:
        _cache[key] = QIcon(pixmap(name, color, size))
    return _cache[key]


def _render_svg(path, size: int, dpr: float = 2.0) -> QPixmap:
    renderer = QSvgRenderer(str(path))
    canvas = QPixmap(round(size * dpr), round(size * dpr))
    canvas.setDevicePixelRatio(dpr)
    canvas.fill(Qt.transparent)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)
    default = renderer.defaultSize()
    ratio = min(size / max(default.width(), 1), size / max(default.height(), 1))
    width = default.width() * ratio
    height = default.height() * ratio
    target = QRectF((size - width) / 2, (size - height) / 2, width, height)
    renderer.render(painter, target)
    painter.end()
    return canvas


def logo_pixmap(size: int = 28) -> QPixmap:
    """The flat brand mark in the active theme's clay."""
    theme = "dark" if palette().is_dark else "light"
    key = (theme, size)
    if key not in _logo_cache:
        name = "cipherbox-mark-dark" if theme == "dark" else "cipherbox-mark"
        _logo_cache[key] = _render_svg(logo_path(name), size)
    return _logo_cache[key]


def mark_pixmap(color: str | None = None, size: int = 28) -> QPixmap:
    """The brand mark in a fixed colour, for use on the clay panel."""
    color = color or "#B4532A"
    source = logo_path("cipherbox-mark").read_text(encoding="utf-8")
    renderer = QSvgRenderer(
        QByteArray(source.replace("#B4532A", color).encode("utf-8"))
    )
    canvas = QPixmap(round(size * 2), round(size * 2))
    canvas.setDevicePixelRatio(2.0)
    canvas.fill(Qt.transparent)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return canvas


def illustration_pixmap(name: str, size: int = 160) -> QPixmap:
    """Render a single-weight line illustration used by empty states."""
    key = (name, size)
    if key not in _illustration_cache:
        _illustration_cache[key] = _render_svg(illustration_path(name), size)
    return _illustration_cache[key]


def logo_icon() -> QIcon:
    return QIcon(logo_pixmap(64))


def app_icon() -> QIcon:
    """Window and EXE icon: the generated multi-size .ico."""
    ico = logo_path("cipherbox").with_suffix(".ico")
    if ico.exists():
        return QIcon(str(ico))
    return logo_icon()


def clear_cache() -> None:
    _cache.clear()
    _pixmap_cache.clear()
    _logo_cache.clear()
    _illustration_cache.clear()


def refresh_all() -> None:
    """Re-icon every widget that knows how to refresh itself."""
    for widget in QApplication.allWidgets():
        for method in ("refresh_icon", "refresh_theme"):
            refresh = getattr(widget, method, None)
            if callable(refresh):
                try:
                    refresh()
                except RuntimeError:
                    continue
        update = getattr(widget, "update", None)
        if callable(update):
            try:
                update()
            except RuntimeError:
                continue
