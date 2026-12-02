"""Active palette derived from the "Emerald Noir" design tokens."""

from __future__ import annotations

from dataclasses import dataclass, fields

from app.ui.theme.tokens import COLOR_SETS, ColorSet


@dataclass(frozen=True)
class Palette:
    """A flattened view of :class:`ColorSet` used by widgets and the QSS."""

    name: str
    bg: str
    bg_from: str
    bg_to: str
    surface: str
    card: str
    card_hover: str
    elevated: str
    border: str
    border_strong: str
    accent: str
    accent_hover: str
    accent_2: str
    accent_text: str
    accent_soft: str
    glow: str
    success: str
    success_soft: str
    warning: str
    warning_soft: str
    danger: str
    danger_soft: str
    info: str
    info_soft: str
    text: str
    text_muted: str
    text_faint: str
    text_on_accent: str

    def tokens(self) -> dict[str, str]:
        """Map token names used in styles.qss to colour values."""
        tokens = {
            f"%{field.name.upper()}%": getattr(self, field.name)
            for field in fields(self)
            if field.name != "name"
        }
        # Short aliases used throughout the stylesheet.
        tokens["%MUTED%"] = self.text_muted
        tokens["%FAINT%"] = self.text_faint
        tokens["%HOVER%"] = self.card_hover
        tokens["%CARD_HOVER%"] = self.card_hover
        tokens["%BORDER_STRONG%"] = self.border_strong
        tokens["%ACCENT_2%"] = self.accent_2
        tokens["%ACCENT_TEXT%"] = self.accent_text
        tokens["%ON_ACCENT%"] = self.text_on_accent
        return tokens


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
