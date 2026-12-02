"""Design tokens for the dark (default) and light themes."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Palette:
    name: str
    bg: str
    surface: str
    elevated: str
    hover: str
    border: str
    accent: str
    accent_hover: str
    accent_soft: str
    success: str
    success_soft: str
    warning: str
    warning_soft: str
    danger: str
    danger_soft: str
    text: str
    text_muted: str
    text_faint: str

    def tokens(self) -> dict[str, str]:
        """Map token names used in styles.qss to colour values."""
        tokens = {
            f"%{key.upper()}%": value
            for key, value in asdict(self).items()
            if key != "name"
        }
        # Short aliases used throughout the stylesheet.
        tokens["%MUTED%"] = self.text_muted
        tokens["%FAINT%"] = self.text_faint
        return tokens


DARK = Palette(
    name="dark",
    bg="#0F1117",
    surface="#171A23",
    elevated="#1F2330",
    hover="#242938",
    border="#2A2F3E",
    accent="#6C63FF",
    accent_hover="#8179FF",
    accent_soft="#282550",
    success="#34D399",
    success_soft="#102E26",
    warning="#FBBF24",
    warning_soft="#2E2612",
    danger="#F87171",
    danger_soft="#2E171A",
    text="#F3F4F6",
    text_muted="#9CA3AF",
    text_faint="#6B7280",
)

LIGHT = Palette(
    name="light",
    bg="#F5F6FA",
    surface="#FFFFFF",
    elevated="#F1F3F9",
    hover="#E8ECF5",
    border="#E1E5EF",
    accent="#6C63FF",
    accent_hover="#584FE8",
    accent_soft="#EEECFF",
    success="#059669",
    success_soft="#E6F8F1",
    warning="#B45309",
    warning_soft="#FEF3C7",
    danger="#DC2626",
    danger_soft="#FEF2F2",
    text="#101322",
    text_muted="#5B6274",
    text_faint="#8A91A3",
)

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
