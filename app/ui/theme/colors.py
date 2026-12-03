"""The active palette, derived from the Paper & Clay tokens."""

from __future__ import annotations

from dataclasses import dataclass, fields

from app.ui.theme.tokens import COLOR_SETS, ColorSet


@dataclass(frozen=True)
class Palette:
    """A flattened view of :class:`ColorSet` used by widgets and the QSS."""

    name: str
    bg: str
    sidebar: str
    panel: str
    detail: str
    hairline: str
    hairline_strong: str
    hover: str
    selected: str
    text: str
    secondary: str
    muted: str
    accent: str
    accent_hover: str
    accent_pressed: str
    on_accent: str
    accent_soft: str
    success: str
    warning: str
    danger: str
    danger_soft: str
    shadow: str

    @property
    def is_dark(self) -> bool:
        return self.name == "dark"

    def tokens(self) -> dict[str, str]:
        """Map token placeholders used in styles.qss to colour values."""
        values = {
            f"%{field.name.upper()}%": str(getattr(self, field.name))
            for field in fields(self)
            if field.name != "name"
        }
        values["%TEXT_PRIMARY%"] = self.text
        values["%TEXT_SECONDARY%"] = self.secondary
        values["%TEXT_MUTED%"] = self.muted
        return values


def _palette_from(color_set: ColorSet) -> Palette:
    return Palette(**{field.name: getattr(color_set, field.name) for field in fields(Palette)})


DARK = _palette_from(COLOR_SETS["dark"])
LIGHT = _palette_from(COLOR_SETS["light"])

PALETTES: dict[str, Palette] = {"dark": DARK, "light": LIGHT}
_current: Palette = DARK


def get_palette(name: str) -> Palette:
    return PALETTES.get(name, DARK)


def set_theme(name: str) -> Palette:
    global _current
    _current = get_palette(name)
    return _current


def palette() -> Palette:
    """Return the currently active palette."""
    return _current


def monogram_color(seed: str) -> str:
    """Stable earthy colour for a name or category (no blue, no green)."""
    import hashlib

    from app.ui.theme.tokens import MONOGRAM_COLORS

    digest = hashlib.sha256((seed or "?").strip().casefold().encode("utf-8")).digest()
    return MONOGRAM_COLORS[digest[0] % len(MONOGRAM_COLORS)]
