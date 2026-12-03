"""Design tokens for the "Paper & Clay" interface.

Two colour sets with identical keys, one shape scale and one type scale.
Widgets and the stylesheet read these values; no other module declares a hex
colour.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ColorSet:
    """Colour tokens for one theme."""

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


PAPER = ColorSet(
    name="light",
    bg="#F5F2EC",
    sidebar="#EFEBE3",
    panel="#F5F2EC",
    detail="#FBF9F5",
    hairline="#E2DCD0",
    hairline_strong="#CFC7B8",
    hover="#EDE8DE",
    selected="#E9E3D6",
    text="#1E1A16",
    secondary="#5F584D",
    muted="#8A8072",
    accent="#B4532A",
    accent_hover="#9A4422",
    accent_pressed="#8A3A1B",
    on_accent="#FFF8F0",
    accent_soft="#F4E8E1",
    success="#5E7F3E",
    warning="#94620F",
    danger="#B42318",
    danger_soft="#F7E4E2",
    shadow="#0F1E1A16",
)

INK = ColorSet(
    name="dark",
    bg="#151311",
    sidebar="#121010",
    panel="#171513",
    detail="#1B1816",
    hairline="#2A2622",
    hairline_strong="#3A352F",
    hover="#201D1A",
    selected="#252120",
    text="#ECE5D8",
    secondary="#B3A99A",
    muted="#8A8175",
    accent="#E2875A",
    accent_hover="#EE9A70",
    accent_pressed="#D9774A",
    on_accent="#1A0F08",
    accent_soft="#33251E",
    success="#9DB36B",
    warning="#E0B04A",
    danger="#E5675A",
    danger_soft="#33201D",
    shadow="#00000000",
)

COLOR_SETS: dict[str, ColorSet] = {"light": PAPER, "dark": INK}

# Shape. Rows and buttons 6 px, inputs and dialogs 8 px, nothing larger.
RADIUS = {
    "row": 6,
    "button": 6,
    "input": 8,
    "dialog": 8,
}

# 4 px spacing grid.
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
    "display": 30,
    "title": 26,
    "entry": 32,
    "body": 14,
    "value": 15,
    "label": 11,
    "mono": 14,
}

WINDOW = {
    "default_width": 1200,
    "default_height": 760,
    "min_width": 980,
    "min_height": 620,
    "sidebar": 232,
    "sidebar_rail": 68,
    "list": 340,
    "detail_max": 560,
    "drawer": 440,
    "title_bar": 40,
}

MOTION = {
    "fast": 120,
    "normal": 140,
    "panel": 160,
    "slide": 8,
}

# Earthy monogram palette. No blue, cyan, violet or bright green.
MONOGRAM_COLORS = (
    "#B4532A",  # clay
    "#B7791F",  # ochre
    "#8C3B2E",  # brick
    "#7A6A58",  # taupe
    "#9B6B7A",  # dusty rose
    "#6B7F3A",  # olive
)

# Strength levels map to palette roles so both themes stay in range.
STRENGTH_ROLES = ("danger", "warning", "success", "success")

# QR codes stay dark ink on white in both themes.
QR_INK = "#1E1A16"
QR_PAPER = "#FFFFFF"

FONT_FILES = (
    "Newsreader.ttf",
    "Inter.ttf",
    "JetBrainsMono.ttf",
)

SERIF_STACK = ("Newsreader", "Georgia", "Times New Roman", "serif")
UI_STACK = ("Inter", "Segoe UI Variable Text", "Segoe UI", "Arial", "sans-serif")
MONO_STACK = ("JetBrains Mono", "Cascadia Mono", "Consolas", "Courier New", "monospace")
