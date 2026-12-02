"""Single source of truth for the "Emerald Noir" design system.

Every colour, radius and spacing value used by widgets or the stylesheet is
declared here. Widgets must read the active palette, never hard-code a colour.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ColorSet:
    """Colour tokens for one theme."""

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


DARK_COLORS = ColorSet(
    name="dark",
    bg="#0B0D0C",
    bg_from="#101312",
    bg_to="#0B0D0C",
    surface="#111413",
    card="#161A18",
    card_hover="#1C211E",
    elevated="#222825",
    border="#232927",
    border_strong="#323A36",
    accent="#34D399",
    accent_hover="#5EEAB0",
    accent_2="#BEF264",
    accent_text="#34D399",
    accent_soft="#1A3027",
    glow="#34D399",
    success="#4ADE80",
    success_soft="#12301F",
    warning="#FBBF24",
    warning_soft="#33290F",
    danger="#F87171",
    danger_soft="#331C1C",
    info="#D6D3D1",
    info_soft="#2A2725",
    text="#F2F5F3",
    text_muted="#9AA7A0",
    # Slightly lighter than the source muted value so 12 px captions keep AA.
    text_faint="#7C8A82",
    text_on_accent="#06130D",
)

LIGHT_COLORS = ColorSet(
    name="light",
    bg="#F5F7F4",
    bg_from="#F5F7F4",
    bg_to="#ECF0EA",
    surface="#FFFFFF",
    card="#FFFFFF",
    card_hover="#F3F7F2",
    elevated="#FFFFFF",
    border="#E4E9E2",
    border_strong="#CFD8CD",
    accent="#059669",
    accent_hover="#047857",
    accent_2="#65A30D",
    accent_text="#047857",
    accent_soft="#E7F5EF",
    glow="#059669",
    success="#16A34A",
    success_soft="#E7F6EC",
    warning="#D97706",
    warning_soft="#FDF0E3",
    danger="#DC2626",
    danger_soft="#FDECEC",
    info="#57534E",
    info_soft="#EFECE9",
    text="#101714",
    text_muted="#4B5A52",
    text_faint="#63726A",
    text_on_accent="#FFFFFF",
)

COLOR_SETS: dict[str, ColorSet] = {"dark": DARK_COLORS, "light": LIGHT_COLORS}

# Shape, spacing and type scale. The 8 px grid keeps every screen aligned.
RADIUS = {
    "card": 16,
    "button": 12,
    "input": 12,
    "chip": 999,
    "window": 18,
    "small": 8,
}

SPACING = {
    "xxs": 4,
    "xs": 8,
    "sm": 12,
    "md": 16,
    "lg": 24,
    "xl": 32,
    "xxl": 40,
}

TYPE = {
    "title": 26,
    "heading": 18,
    "subheading": 15,
    "body": 14,
    "caption": 12,
    "label": 11,
}

WINDOW = {
    "default_width": 1200,
    "default_height": 760,
    "min_width": 960,
    "min_height": 600,
    "sidebar": 260,
    "sidebar_rail": 72,
    "list": 400,
    "drawer": 480,
    "title_bar": 40,
}

MOTION = {
    "fast": 150,
    "normal": 180,
    "slow": 220,
}

# Avatar and category colours. Every value is green, warm or neutral: no blue.
AVATAR_COLORS = [
    "#34D399",  # emerald
    "#A3E635",  # lime
    "#FBBF24",  # amber
    "#FB923C",  # orange
    "#F87171",  # coral
    "#FB7185",  # rose
    "#D8A7B1",  # mauve
    "#D6C7A1",  # sand
    "#9DB8A0",  # sage
]

# Strength meter segments: weak, fair, good, excellent.
STRENGTH_COLORS = ("#F87171", "#FBBF24", "#A3E635", "#34D399")

# Ink used by QR codes on their white tile. Deliberately theme independent.
QR_INK = "#0B0D0C"
