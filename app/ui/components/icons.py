"""Load the custom outline SVG icons and recolour them for the active theme."""

from __future__ import annotations

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from app.resources import icon_path, illustration_path, logo_path
from app.ui.theme.colors import palette

# The placeholder stroke colour in every generated icon file.
PLACEHOLDER = "#F2F5F3"

_cache: dict[tuple[str, str, int], QIcon] = {}
_duotone_cache: dict[tuple[str, str, int], QIcon] = {}
_pixmap_cache: dict[tuple[str, str, int], QPixmap] = {}
_duotone_pixmaps: dict[tuple[str, str, int], QPixmap] = {}
_logo_cache: dict[int, QPixmap] = {}
_illustration_cache: dict[tuple[str, int], QPixmap] = {}


def colored_svg(name: str, color: str, *, width: float | None = None) -> str:
    """Return an icon's SVG source with the theme colour applied."""
    text = icon_path(name).read_text(encoding="utf-8").replace(PLACEHOLDER, color)
    if width is not None:
        text = text.replace('stroke-width="2"', f'stroke-width="{width}"')
    return text


def pixmap(name: str, color: str, size: int = 20, dpr: float = 2.0) -> QPixmap:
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


def duotone_pixmap(name: str, color: str, size: int = 20, dpr: float = 2.0) -> QPixmap:
    """Two-tone icon: a 15 percent accent underlay beneath the solid stroke."""
    key = (name, color, size)
    if key in _duotone_pixmaps:
        return _duotone_pixmaps[key]
    canvas = QPixmap(round(size * dpr), round(size * dpr))
    canvas.setDevicePixelRatio(dpr)
    canvas.fill(Qt.transparent)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)

    underlay = QSvgRenderer(
        QByteArray(colored_svg(name, color, width=7).encode("utf-8"))
    )
    painter.setOpacity(0.15)
    underlay.render(painter, QRectF(0, 0, size, size))

    painter.setOpacity(1.0)
    normal = QSvgRenderer(QByteArray(colored_svg(name, color).encode("utf-8")))
    normal.render(painter, QRectF(0, 0, size, size))
    painter.end()
    _duotone_pixmaps[key] = canvas
    return canvas


def duotone_icon(name: str, color: str, size: int = 20) -> QIcon:
    key = (name, color, size)
    if key not in _duotone_cache:
        _duotone_cache[key] = QIcon(duotone_pixmap(name, color, size))
    return _duotone_cache[key]


def icon(name: str, color: str | None = None, size: int = 20) -> QIcon:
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
    # Preserve the artwork's aspect ratio inside the square canvas.
    default = renderer.defaultSize()
    ratio = min(size / max(default.width(), 1), size / max(default.height(), 1))
    width = default.width() * ratio
    height = default.height() * ratio
    target = QRectF((size - width) / 2, (size - height) / 2, width, height)
    renderer.render(painter, target)
    painter.end()
    return canvas


def logo_pixmap(size: int = 40) -> QPixmap:
    """Render the CipherBox brand mark at the requested logical size."""
    if size not in _logo_cache:
        _logo_cache[size] = _render_svg(logo_path(), size)
    return _logo_cache[size]


def illustration_pixmap(name: str, size: int = 220) -> QPixmap:
    """Render a gradient line illustration used by empty states."""
    key = (name, size)
    if key not in _illustration_cache:
        _illustration_cache[key] = _render_svg(
            illustration_path(name), size, dpr=2.0
        )
    return _illustration_cache[key]


def logo_icon() -> QIcon:
    return QIcon(logo_pixmap(64))


def app_icon() -> QIcon:
    """Window/EXE icon. Prefers the generated multi-size .ico."""
    ico = logo_path("cipherbox").with_suffix(".ico")
    if ico.exists():
        return QIcon(str(ico))
    return logo_icon()


def clear_cache() -> None:
    _cache.clear()
    _duotone_cache.clear()
    _pixmap_cache.clear()
    _duotone_pixmaps.clear()
    _logo_cache.clear()
    _illustration_cache.clear()


def refresh_all() -> None:
    """Re-icon every widget that knows how to refresh itself."""
    for widget in QApplication.allWidgets():
        refresh = getattr(widget, "refresh_icon", None)
        if callable(refresh):
            try:
                refresh()
            except RuntimeError:
                # Widget was deleted between iteration and refresh.
                continue
        update = getattr(widget, "refresh_theme", None)
        if callable(update):
            try:
                update()
            except RuntimeError:
                continue
