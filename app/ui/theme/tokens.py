"""Single source of truth for the "Midnight Aurora" design system.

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


DARK_COLORS = ColorSet(
    name="dark",
    bg="#0A0D14",
    bg_from="#0F1420",
    bg_to="#0A0D14",
    surface="#121723",
    card="#171D2B",
    card_hover="#1D2434",
    elevated="#212A3D",
    border="#232B3D",
    border_strong="#303A52",
    accent="#7C5CFF",
    accent_hover="#9378FF",
    accent_2="#22D3EE",
    accent_soft="#212142",
    glow="#7C5CFF",
    success="#34D399",
    success_soft="#10291F",
    warning="#FBBF24",
    warning_soft="#2E2612",
    danger="#FB7185",
    danger_soft="#2E1A22",
    info="#38BDF8",
    info_soft="#10293A",
    text="#F1F5F9",
    text_muted="#94A3B8",
    # Slightly lighter than the source palette so 12 px captions still meet AA.
    text_faint="#7F8CA3",
)

LIGHT_COLORS = ColorSet(
    name="light",
    bg="#F4F6FB",
    bg_from="#EDF1FB",
    bg_to="#F4F6FB",
    surface="#FFFFFF",
    card="#FFFFFF",
    card_hover="#F3F6FD",
    elevated="#FFFFFF",
    border="#E3E8F2",
    border_strong="#CBD5E6",
    accent="#7C5CFF",
    accent_hover="#6847F0",
    accent_2="#0891B2",
    accent_soft="#ECE9FF",
    glow="#7C5CFF",
    success="#059669",
    success_soft="#E6F8F1",
    warning="#B45309",
    warning_soft="#FEF3C7",
    danger="#E11D48",
    danger_soft="#FFF1F4",
    info="#0284C7",
    info_soft="#E0F2FE",
    text="#0F172A",
    text_muted="#5A6479",
    text_faint="#64748B",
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

# Deterministic avatar gradients: (start, end). Chosen for contrast on dark.
AVATAR_GRADIENTS = [
    ("#7C5CFF", "#22D3EE"),
    ("#FB7185", "#FBBF24"),
    ("#34D399", "#22D3EE"),
    ("#38BDF8", "#7C5CFF"),
    ("#F472B6", "#7C5CFF"),
    ("#FBBF24", "#FB7185"),
    ("#2DD4BF", "#3B82F6"),
    ("#A78BFA", "#F472B6"),
]
