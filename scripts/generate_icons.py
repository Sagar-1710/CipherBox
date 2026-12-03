"""Generate the CipherBox icon set, line illustrations and logo files.

One style for every icon: 24x24 viewBox, 1.5 px stroke, round caps and joins,
outline only, no fills. The stroke colour is a placeholder the runtime swaps
for the active theme colour.

Run:

    .venv/Scripts/python.exe scripts/generate_icons.py
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICON_DIR = ROOT / "assets" / "icons"
ILLUSTRATION_DIR = ROOT / "assets" / "illustrations"
LOGO_DIR = ROOT / "assets" / "logo"

STROKE = "#8A8175"
CLAY = "#B4532A"
CLAY_DARK = "#E2875A"
INK = "#1E1A16"
PAPER_INK = "#ECE5D8"

ICONS: dict[str, str] = {
    "lock": """
        <rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/>
        <path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>
        <path d="M12 14.5v2.5"/>
    """,
    "unlock": """
        <rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/>
        <path d="M8 10.5V7.5a4 4 0 0 1 7.7-1.3"/>
        <path d="M12 14.5v2.5"/>
    """,
    "key": """
        <circle cx="8.5" cy="8.5" r="3.75"/>
        <path d="m11.2 11.2 8.3 8.3"/>
        <path d="m16.4 16.4 2-2"/>
        <path d="m13.7 13.7 2-2"/>
    """,
    "shield": """
        <path d="M12 3.5 19 6.2v5.4c0 4.4-2.9 7.4-7 8.5-4.1-1.1-7-4.1-7-8.5V6.2L12 3.5Z"/>
    """,
    "shield-check": """
        <path d="M12 3.5 19 6.2v5.4c0 4.4-2.9 7.4-7 8.5-4.1-1.1-7-4.1-7-8.5V6.2L12 3.5Z"/>
        <path d="m9 12 2.2 2.2 3.9-4"/>
    """,
    "box": """
        <path d="m12 2.8 8 4.6v9.2l-8 4.6-8-4.6V7.4l8-4.6Z"/>
        <path d="m4.2 7.5 7.8 4.5 7.8-4.5"/>
        <path d="M12 12v9"/>
    """,
    "all-items": """
        <rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/>
        <rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/>
        <rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/>
        <rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/>
    """,
    "eye": """
        <path d="M2.8 12S6.3 6.2 12 6.2 21.2 12 21.2 12 17.7 17.8 12 17.8 2.8 12 2.8 12Z"/>
        <circle cx="12" cy="12" r="2.6"/>
    """,
    "eye-off": """
        <path d="M4.2 8.2C3.2 9.5 2.8 12 2.8 12s3.5 5.8 9.2 5.8c1.6 0 3-.4 4.2-1"/>
        <path d="M9.4 6.6c.8-.3 1.7-.4 2.6-.4 5.7 0 9.2 5.8 9.2 5.8s-.7 1.1-2 2.3"/>
        <path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>
        <path d="m4 4 16 16"/>
    """,
    "copy": """
        <rect x="8.5" y="8.5" width="11" height="11" rx="2"/>
        <path d="M15.5 8.5v-2a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h2"/>
    """,
    "search": """
        <circle cx="10.8" cy="10.8" r="6.3"/>
        <path d="m15.4 15.4 4.1 4.1"/>
    """,
    "plus": """
        <path d="M12 5v14M5 12h14"/>
    """,
    "minus": """
        <path d="M5 12h14"/>
    """,
    "star": """
        <path d="m12 3.6 2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8L3.5 9.8l5.9-.9L12 3.6Z"/>
    """,
    "star-filled": """
        <path d="m12 3.6 2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8L3.5 9.8l5.9-.9L12 3.6Z" fill="currentColor"/>
    """,
    "trash": """
        <path d="M4.5 6.5h15"/>
        <path d="M9 6.5V4.8a1.3 1.3 0 0 1 1.3-1.3h3.4A1.3 1.3 0 0 1 15 4.8v1.7"/>
        <path d="m6.3 6.5.8 12a1.8 1.8 0 0 0 1.8 1.7h6.2a1.8 1.8 0 0 0 1.8-1.7l.8-12"/>
        <path d="M10.4 10.5v6M13.6 10.5v6"/>
    """,
    "edit": """
        <path d="M4.5 19.5h4l11-11a2.1 2.1 0 0 0-3-3l-11 11v3Z"/>
        <path d="m14.6 6.4 3 3"/>
    """,
    "settings": """
        <circle cx="12" cy="12" r="2.9"/>
        <path d="M12 2.8v2.1M12 19.1v2.1M4.5 12H2.4M21.6 12h-2.1M6.7 6.7 5.2 5.2M18.8 18.8l-1.5-1.5M6.7 17.3l-1.5 1.5M18.8 5.2l-1.5 1.5"/>
    """,
    "clock": """
        <circle cx="12" cy="12" r="8.5"/>
        <path d="M12 7.5V12l3.2 1.9"/>
    """,
    "user": """
        <circle cx="12" cy="8.3" r="3.8"/>
        <path d="M4.8 20c.6-3.4 3.6-5.6 7.2-5.6s6.6 2.2 7.2 5.6"/>
    """,
    "globe": """
        <circle cx="12" cy="12" r="8.5"/>
        <path d="M3.5 12h17"/>
        <path d="M12 3.5c2.4 2.3 3.6 5.2 3.6 8.5S14.4 18.2 12 20.5c-2.4-2.3-3.6-5.2-3.6-8.5S9.6 5.8 12 3.5Z"/>
    """,
    "chevron-left": """
        <path d="m14.5 5.5-6.5 6.5 6.5 6.5"/>
    """,
    "chevron-right": """
        <path d="m9.5 5.5 6.5 6.5-6.5 6.5"/>
    """,
    "chevron-down": """
        <path d="m5.5 9.5 6.5 6.5 6.5-6.5"/>
    """,
    "arrow-right": """
        <path d="M4.5 12h15M14 6.5l5.5 5.5L14 17.5"/>
    """,
    "win-close": """
        <path d="m6.5 6.5 11 11M17.5 6.5l-11 11"/>
    """,
    "win-minimize": """
        <path d="M6.5 12h11"/>
    """,
    "win-maximize": """
        <rect x="6.5" y="6.5" width="11" height="11" rx="1.5"/>
    """,
    "win-restore": """
        <rect x="5.5" y="8.5" width="9" height="9" rx="1.5"/>
        <path d="M9 8.5V6.8a1.3 1.3 0 0 1 1.3-1.3h6.9A1.3 1.3 0 0 1 18.5 6.8v6.9a1.3 1.3 0 0 1-1.3 1.3h-1.7"/>
    """,
    "check": """
        <path d="m5.5 12.5 4.2 4.2 8.8-9"/>
    """,
    "warning": """
        <path d="M12 4.2 21 19.5H3L12 4.2Z"/>
        <path d="M12 10v4.2M12 16.8v.2"/>
    """,
    "info": """
        <circle cx="12" cy="12" r="8.5"/>
        <path d="M12 11v5.4M12 7.8v.2"/>
    """,
    "refresh": """
        <path d="M19.2 9.2A7.7 7.7 0 0 0 5.4 7.1L3.8 9"/>
        <path d="M3.8 4.5V9h4.5"/>
        <path d="M4.8 14.8a7.7 7.7 0 0 0 13.8 2.1l1.6-1.9"/>
        <path d="M20.2 19.5V15h-4.5"/>
    """,
    "download": """
        <path d="M12 3.8v11.4"/>
        <path d="m7.5 11 4.5 4.5L16.5 11"/>
        <path d="M4.5 19.5h15"/>
    """,
    "upload": """
        <path d="M12 15.2V3.8"/>
        <path d="M7.5 8 12 3.5 16.5 8"/>
        <path d="M4.5 19.5h15"/>
    """,
    "wifi": """
        <path d="M3.5 9.2a13 13 0 0 1 17 0"/>
        <path d="M6.7 12.4a8.4 8.4 0 0 1 10.6 0"/>
        <path d="M9.7 15.5a4 4 0 0 1 4.6 0"/>
        <path d="M12 18.6v.2"/>
    """,
    "card": """
        <rect x="3.5" y="5.5" width="17" height="13" rx="2"/>
        <path d="M3.5 10h17"/>
        <path d="M7 14.5h3.5"/>
    """,
    "note": """
        <path d="M5.5 3.5h9L18.5 8v12.5h-13V3.5Z"/>
        <path d="M14.5 3.5V8h4"/>
        <path d="M8.5 12h7M8.5 15.5h5"/>
    """,
    "folder": """
        <path d="M3.5 6.5a1.5 1.5 0 0 1 1.5-1.5h4l2 2.5h7.5a1.5 1.5 0 0 1 1.5 1.5v9a1.5 1.5 0 0 1-1.5 1.5H5a1.5 1.5 0 0 1-1.5-1.5v-11.5Z"/>
    """,
    "cloud-off": """
        <path d="M7.2 18.5h10a3.8 3.8 0 0 0 .6-7.5 5.6 5.6 0 0 0-1.3-3.2"/>
        <path d="M9.4 7.6A5.5 5.5 0 0 0 6.2 13 3.4 3.4 0 0 0 7.2 18.5"/>
        <path d="m4 4 16 16"/>
    """,
    "check-on-accent": """
        <path d="m5.5 12.5 4.2 4.2 8.8-9"/>
    """,
}

ILLUSTRATIONS: dict[str, str] = {
    "empty-vault": """
        <rect x="34" y="52" width="92" height="64" rx="6"/>
        <path d="M34 66h92"/>
        <path d="M72 84a8 8 0 0 1 16 0"/>
        <circle cx="80" cy="88" r="5"/>
        <path d="M80 93v9"/>
        <path d="M50 128h60"/>
    """,
    "no-results": """
        <circle cx="76" cy="66" r="26"/>
        <path d="m95 85 20 20"/>
        <path d="M62 66h28M62 74h18"/>
    """,
    "no-selection": """
        <path d="M44 44h50l18 18v46H44V44Z"/>
        <path d="M94 44v18h18"/>
        <path d="M58 76h40M58 88h28"/>
        <path d="M44 44 30 60v48h14"/>
    """,
}


def icon_svg(body: str, stroke: str = STROKE, width: str = "1.5") -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24" fill="none" stroke="' + stroke + '" '
        'stroke-width="' + width + '" stroke-linecap="round" '
        'stroke-linejoin="round">' + body + "</svg>\n"
    )


KEYHOLE_BODY = (
    "M9 3h14a6 6 0 0 1 6 6v14a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6V9a6 6 0 0 1 6-6Z"
    "M16 10.2a3.4 3.4 0 0 0-2 6.2V21h4v-4.6a3.4 3.4 0 0 0-2-6.2Z"
)
KEYHOLE_SMALL_BODY = (
    "M9 2h14a7 7 0 0 1 7 7v14a7 7 0 0 1-7 7H9a7 7 0 0 1-7-7V9a7 7 0 0 1 7-7Z"
    "M16 9.5a4.3 4.3 0 0 0-2.4 7.9V22h4.8v-4.6A4.3 4.3 0 0 0 16 9.5Z"
)


def mark_svg(fill: str, body: str = KEYHOLE_BODY, size: int = 32) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 32 32">\n'
        f'  <path fill-rule="evenodd" fill="{fill}" d="{body}"/>\n'
        "</svg>\n"
    )


def full_svg(mark_color: str, text_color: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="216" height="48" '
        'viewBox="0 0 216 48">\n'
        f'  <g transform="translate(4 8)">\n'
        f'    <path fill-rule="evenodd" fill="{mark_color}" d="{KEYHOLE_BODY}" '
        'transform="scale(1)"/>\n'
        "  </g>\n"
        f'  <text x="46" y="33" font-family="Newsreader, Georgia, serif" '
        f'font-size="27" fill="{text_color}" letter-spacing="-0.3">CipherBox</text>\n'
        "</svg>\n"
    )


def main() -> None:
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    ILLUSTRATION_DIR.mkdir(parents=True, exist_ok=True)
    LOGO_DIR.mkdir(parents=True, exist_ok=True)

    for name, body in ICONS.items():
        stroke = STROKE
        if name == "check-on-accent":
            stroke = "#FFF8F0"
        (ICON_DIR / f"{name}.svg").write_text(icon_svg(body, stroke), encoding="utf-8")
    # A dark check mark for the ink theme (accent is light there).
    (ICON_DIR / "check-on-accent-dark.svg").write_text(
        icon_svg(ICONS["check-on-accent"], "#1A0F08"), encoding="utf-8"
    )
    # Chevron used inside QComboBox images, where QSS cannot re-tint.
    (ICON_DIR / "chevron-down-muted.svg").write_text(
        icon_svg(ICONS["chevron-down"], "#8A8175"), encoding="utf-8"
    )

    for name, body in ILLUSTRATIONS.items():
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="140" '
            'viewBox="0 0 160 140" fill="none" stroke="#8A8175" stroke-width="1.5" '
            'stroke-linecap="round" stroke-linejoin="round">'
            + body
            + "</svg>\n"
        )
        (ILLUSTRATION_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")

    (LOGO_DIR / "cipherbox-mark.svg").write_text(mark_svg(CLAY), encoding="utf-8")
    (LOGO_DIR / "cipherbox-mark-dark.svg").write_text(mark_svg(CLAY_DARK), encoding="utf-8")
    (LOGO_DIR / "cipherbox-mark-small.svg").write_text(
        mark_svg(CLAY, KEYHOLE_SMALL_BODY, 16), encoding="utf-8"
    )
    (LOGO_DIR / "cipherbox-full-light.svg").write_text(
        full_svg(CLAY, INK), encoding="utf-8"
    )
    (LOGO_DIR / "cipherbox-full-dark.svg").write_text(
        full_svg(CLAY_DARK, PAPER_INK), encoding="utf-8"
    )
    (LOGO_DIR / "cipherbox-mono-white.svg").write_text(
        full_svg("#FFFFFF", "#FFFFFF"), encoding="utf-8"
    )
    (LOGO_DIR / "cipherbox-mono-black.svg").write_text(
        full_svg("#000000", "#000000"), encoding="utf-8"
    )

    for obsolete in (
        "cipherbox.svg",
        "cipherbox_full.svg",
        "cipherbox_light.svg",
        "cipherbox_monochrome.svg",
        "cipherbox_monochrome_black.svg",
        "cipherbox.png",
        "cipherbox-logo-preview.png",
    ):
        path = LOGO_DIR / obsolete
        if path.exists():
            path.unlink()

    print(f"wrote {len(ICONS) + 2} icons, {len(ILLUSTRATIONS)} illustrations and 7 logos")


if __name__ == "__main__":
    main()
