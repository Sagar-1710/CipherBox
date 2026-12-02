"""Generate CipherBox's custom SVG icon set, illustrations and logo files.

All icons share one style: 24x24 viewBox, 2 px stroke, round caps and joins,
outline only. The stroke colour is a placeholder that the runtime replaces
with the active theme colour.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICON_DIR = ROOT / "assets" / "icons"
ILLUSTRATION_DIR = ROOT / "assets" / "illustrations"
LOGO_DIR = ROOT / "assets" / "logo"

STROKE = "#F2F5F3"
ACCENT = "#34D399"
ACCENT_2 = "#BEF264"
ACCENT_ON = "#06130D"

ICONS: dict[str, str] = {
    "lock": """
        <rect x="4" y="10.5" width="16" height="10" rx="3"/>
        <path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>
        <path d="M12 14.5v2.5"/>
    """,
    "unlock": """
        <rect x="4" y="10.5" width="16" height="10" rx="3"/>
        <path d="M8 10.5V7.5a4 4 0 0 1 7.8-1.2"/>
        <path d="M12 14.5v2.5"/>
    """,
    "key": """
        <circle cx="8" cy="8" r="4"/>
        <path d="M10.8 10.8 20 20"/>
        <path d="m16.5 16.5 2-2"/>
        <path d="m13.5 13.5 2-2"/>
    """,
    "shield": """
        <path d="M12 3.5 19.5 6.3v5.5c0 4.6-3.1 7.6-7.5 8.7-4.4-1.1-7.5-4.1-7.5-8.7V6.3L12 3.5Z"/>
        <path d="m9 12 2.2 2.2L15.5 10"/>
    """,
    "shield-check": """
        <path d="M12 3.5 19.5 6.3v5.5c0 4.6-3.1 7.6-7.5 8.7-4.4-1.1-7.5-4.1-7.5-8.7V6.3L12 3.5Z"/>
        <path d="m8.8 12 2.2 2.2 4.2-4.2"/>
    """,
    "box": """
        <path d="m12 2.8 8 4.6v9.2l-8 4.6-8-4.6V7.4l8-4.6Z"/>
        <path d="m4.2 7.5 7.8 4.5 7.8-4.5"/>
        <path d="M12 12v9"/>
    """,
    "all-items": """
        <rect x="3.5" y="3.5" width="7" height="7" rx="2"/>
        <rect x="13.5" y="3.5" width="7" height="7" rx="2"/>
        <rect x="3.5" y="13.5" width="7" height="7" rx="2"/>
        <rect x="13.5" y="13.5" width="7" height="7" rx="2"/>
    """,
    "eye": """
        <path d="M2.5 12S6 6 12 6s9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6Z"/>
        <circle cx="12" cy="12" r="2.7"/>
    """,
    "eye-off": """
        <path d="M4 4l16 16"/>
        <path d="M9.9 5.2A10.6 10.6 0 0 1 12 5c6 0 9.5 7 9.5 7a17 17 0 0 1-3.3 3.9"/>
        <path d="M6.2 7.1C3.8 8.8 2.5 12 2.5 12S6 19 12 19c1.5 0 2.9-.4 4.1-1.1"/>
        <path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>
    """,
    "copy": """
        <rect x="9" y="9" width="11.5" height="11.5" rx="2.5"/>
        <path d="M15 5.5V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h.5"/>
    """,
    "plus": """<path d="M12 5v14"/><path d="M5 12h14"/>""",
    "minus": """<path d="M5 12h14"/>""",
    "edit": """
        <path d="M12 20h9"/>
        <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5Z"/>
    """,
    "trash": """
        <path d="M4 7h16"/>
        <path d="M9.5 7V4.5h5V7"/>
        <path d="m6.5 7 1 13h9l1-13"/>
        <path d="M10 11v5.5"/>
        <path d="M14 11v5.5"/>
    """,
    "search": """
        <circle cx="11" cy="11" r="7"/>
        <path d="m16.5 16.5 3.8 3.8"/>
    """,
    "star": """
        <path d="m12 3.6 2.65 5.37 5.93.86-4.29 4.18 1.01 5.9L12 17.13l-5.3 2.78 1.01-5.9-4.29-4.18 5.93-.86L12 3.6Z"/>
    """,
    "star-filled": """
        <path d="m12 3.6 2.65 5.37 5.93.86-4.29 4.18 1.01 5.9L12 17.13l-5.3 2.78 1.01-5.9-4.29-4.18 5.93-.86L12 3.6Z"
              fill="#FBBF24" stroke="#FBBF24"/>
    """,
    "clock": """
        <circle cx="12" cy="12" r="8.5"/>
        <path d="M12 7.5V12l3 2"/>
    """,
    "folder": """
        <path d="M3.5 7.5A2.5 2.5 0 0 1 6 5h3.6l2 2H18a2.5 2.5 0 0 1 2.5 2.5v7A2.5 2.5 0 0 1 18 19H6a2.5 2.5 0 0 1-2.5-2.5v-9Z"/>
    """,
    "globe": """
        <circle cx="12" cy="12" r="8.5"/>
        <path d="M3.5 12h17"/>
        <path d="M12 3.5c2.4 2.3 3.7 5.3 3.7 8.5s-1.3 6.2-3.7 8.5c-2.4-2.3-3.7-5.3-3.7-8.5S9.6 5.8 12 3.5Z"/>
    """,
    "settings": """
        <circle cx="12" cy="12" r="3.2"/>
        <path d="M19.5 14.5a1.7 1.7 0 0 0 .34 1.87l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.87-.34 1.7 1.7 0 0 0-1.03 1.56V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.55 1.7 1.7 0 0 0-1.88.34l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .34-1.87 1.7 1.7 0 0 0-1.56-1.03H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.55-1.1 1.7 1.7 0 0 0-.34-1.88l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.7 1.7 0 0 0 1.87.34H9a1.7 1.7 0 0 0 1.03-1.56V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1.03 1.56 1.7 1.7 0 0 0 1.87-.34l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.34 1.87V9c0 .68.4 1.3 1.03 1.56H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.4 1.03Z"/>
    """,
    "refresh": """
        <path d="M20.5 12a8.5 8.5 0 1 1-2.5-6"/>
        <path d="M20.5 4v5h-5"/>
    """,
    "check": """<path d="m5 12.5 4.5 4.5L19 7"/>""",
    "warning": """
        <path d="M12 3.6 21.2 20H2.8L12 3.6Z"/>
        <path d="M12 9v4.7"/>
        <path d="M12 17.2h.01"/>
    """,
    "info": """
        <circle cx="12" cy="12" r="8.5"/>
        <path d="M12 11v5.5"/>
        <path d="M12 7.8h.01"/>
    """,
    "user": """
        <circle cx="12" cy="8" r="3.8"/>
        <path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/>
    """,
    "wifi": """
        <path d="M2.5 8.8a14 14 0 0 1 19 0"/>
        <path d="M5.8 12.3a9 9 0 0 1 12.4 0"/>
        <path d="M9 15.7a4.2 4.2 0 0 1 6 0"/>
        <path d="M12 19h.01"/>
    """,
    "card": """
        <rect x="2.5" y="5" width="19" height="14" rx="3"/>
        <path d="M2.5 9.5h19"/>
        <path d="M6.5 15h4"/>
    """,
    "note": """
        <path d="M5 4.5h11l3 3V19.5H5V4.5Z"/>
        <path d="M8.5 9h7"/>
        <path d="M8.5 12.5h7"/>
        <path d="M8.5 16h4"/>
    """,
    "cloud-off": """
        <path d="M18.5 18.5H7a4.5 4.5 0 0 1-.7-8.95"/>
        <path d="M8.8 5.9A5.5 5.5 0 0 1 18 9.5a4 4 0 0 1 1.3 7.6"/>
        <path d="m3 3 18 18"/>
    """,
    "download": """
        <path d="M12 3.5v11.5"/>
        <path d="m7.5 10.5 4.5 4.5 4.5-4.5"/>
        <path d="M4 20.5h16"/>
    """,
    "upload": """
        <path d="M12 20.5V8.5"/>
        <path d="M7.5 13 12 8.5l4.5 4.5"/>
        <path d="M4 3.5h16"/>
    """,
    "win-minimize": """<path d="M5 12h14"/>""",
    "win-maximize": """<rect x="5" y="5" width="14" height="14" rx="2"/>""",
    "win-restore": """
        <rect x="5" y="8.5" width="10.5" height="10.5" rx="2"/>
        <path d="M8.5 8.5V6.5A1.5 1.5 0 0 1 10 5h7.5A1.5 1.5 0 0 1 19 6.5V14a1.5 1.5 0 0 1-1.5 1.5H16"/>
    """,
    "win-close": """
        <path d="m6 6 12 12"/>
        <path d="M18 6 6 18"/>
    """,
    "chevron-left": """<path d="m14.5 6-6 6 6 6"/>""",
    "chevron-right": """<path d="m9.5 6 6 6-6 6"/>""",
    "chevron-down": """<path d="m6 9.5 6 6 6-6"/>""",
}


def icon_svg(body: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24" fill="none" '
        f'stroke="{STROKE}" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">\n'
        f"{body.strip()}\n"
        "</svg>\n"
    )


# ------------------------------------------------------------------ brand
# The keyhole is centred on the front-left face: its 44 px tall bounds
# (y 130..174) and 26 px wide bounds (x 74..100) share the face centre (87, 152).
KEYHOLE_MASK = """
    <mask id="keyhole">
      <rect width="256" height="256" fill="#ffffff"/>
      <circle cx="87" cy="143" r="13" fill="#000000"/>
      <path d="M78 150h18l-4 24H82z" fill="#000000"/>
    </mask>
"""

CUBE_GEOMETRY = """
    <path d="M128 34 210 82 128 130 46 82Z" fill="url(#topFace)"/>
    <path d="M46 82 128 130v92L46 174Z" fill="url(#leftFace)" mask="url(#keyhole)"/>
    <path d="M210 82 128 130v92l82-48Z" fill="url(#rightFace)"/>
"""

GRADIENTS = """
    <linearGradient id="topFace" x1="87" y1="34" x2="128" y2="130" gradientUnits="userSpaceOnUse">
      <stop stop-color="#4CD8A5"/>
      <stop offset="1" stop-color="#C5F47B"/>
    </linearGradient>
    <linearGradient id="leftFace" x1="46" y1="82" x2="128" y2="222" gradientUnits="userSpaceOnUse">
      <stop stop-color="#34D399"/>
      <stop offset="1" stop-color="#BEF264"/>
    </linearGradient>
    <linearGradient id="rightFace" x1="128" y1="130" x2="210" y2="222" gradientUnits="userSpaceOnUse">
      <stop stop-color="#2CB382"/>
      <stop offset="1" stop-color="#A2CE55"/>
    </linearGradient>
    <linearGradient id="wordGradient" x1="206" y1="70" x2="480" y2="140" gradientUnits="userSpaceOnUse">
      <stop stop-color="#34D399"/>
      <stop offset="1" stop-color="#BEF264"/>
    </linearGradient>
""" + KEYHOLE_MASK

LIGHT_GRADIENTS = """
    <linearGradient id="topFace" x1="87" y1="34" x2="128" y2="130" gradientUnits="userSpaceOnUse">
      <stop stop-color="#34B98B"/>
      <stop offset="1" stop-color="#7BB82A"/>
    </linearGradient>
    <linearGradient id="leftFace" x1="46" y1="82" x2="128" y2="222" gradientUnits="userSpaceOnUse">
      <stop stop-color="#059669"/>
      <stop offset="1" stop-color="#65A30D"/>
    </linearGradient>
    <linearGradient id="rightFace" x1="128" y1="130" x2="210" y2="222" gradientUnits="userSpaceOnUse">
      <stop stop-color="#047F59"/>
      <stop offset="1" stop-color="#569B0B"/>
    </linearGradient>
    <linearGradient id="wordGradient" x1="206" y1="70" x2="480" y2="140" gradientUnits="userSpaceOnUse">
      <stop stop-color="#059669"/>
      <stop offset="1" stop-color="#65A30D"/>
    </linearGradient>
""" + KEYHOLE_MASK


def logo_icon_svg(gradients: str = GRADIENTS, stroke: str = "#0B2A1E") -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" '
        'viewBox="0 0 256 256" fill="none">\n'
        "  <defs>" + gradients + "  </defs>\n"
        f'  <g stroke="{stroke}" stroke-width="6" stroke-linejoin="round">'
        + CUBE_GEOMETRY
        + "  </g>\n</svg>\n"
    )


def logo_monochrome_svg(color: str = "#FFFFFF", top_opacity: str = "0.78") -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" '
        'viewBox="0 0 256 256" fill="none">\n'
        "  <defs>" + KEYHOLE_MASK + "  </defs>\n"
        f'  <g fill="{color}" stroke="{color}" stroke-width="2" stroke-linejoin="round">\n'
        f'    <path d="M128 34 210 82 128 130 46 82Z" fill-opacity="{top_opacity}"/>\n'
        '    <path d="M46 82 128 130v92L46 174Z" mask="url(#keyhole)"/>\n'
        '    <path d="M210 82 128 130v92l82-48Z" fill-opacity="0.9"/>\n'
        "  </g>\n</svg>\n"
    )


def logo_full_svg() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="220" '
        'viewBox="0 0 760 220" fill="none">\n'
        "  <defs>" + GRADIENTS + "  </defs>\n"
        '  <g transform="translate(16 30) scale(0.625)" '
        'stroke="#0B2A1E" stroke-width="8" stroke-linejoin="round">'
        + CUBE_GEOMETRY
        + "  </g>\n"
        '  <text x="206" y="132" font-family="Inter, Segoe UI, sans-serif" '
        'font-size="78" font-weight="700" letter-spacing="-1.5">'
        '<tspan fill="#F2F5F3">Cipher</tspan>'
        '<tspan fill="url(#wordGradient)">Box</tspan></text>\n'
        '  <text x="210" y="168" font-family="Inter, Segoe UI, sans-serif" '
        'font-size="20" letter-spacing="0.4" fill="#9AA7A0">'
        "Encrypted password vault</text>\n"
        "</svg>\n"
    )


# --------------------------------------------------------- illustrations
def illustration_svg(viewbox: str, body: str, opacity: float = 0.55) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="180" '
        f'viewBox="{viewbox}" fill="none">\n'
        "  <defs>\n"
        '    <linearGradient id="aurora" x1="0" y1="0" x2="1" y2="1">\n'
        f'      <stop stop-color="{ACCENT}"/>\n'
        f'      <stop offset="1" stop-color="{ACCENT_2}"/>\n'
        "    </linearGradient>\n"
        '    <radialGradient id="blob" cx="0.5" cy="0.5" r="0.5">\n'
        f'      <stop stop-color="{ACCENT}" stop-opacity="0.22"/>\n'
        f'      <stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>\n'
        "    </radialGradient>\n"
        "  </defs>\n"
        '  <ellipse cx="120" cy="96" rx="98" ry="72" fill="url(#blob)"/>\n'
        f'  <g stroke="url(#aurora)" stroke-width="2.2" stroke-linecap="round" '
        f'stroke-linejoin="round" opacity="{opacity}">\n{body.strip()}\n  </g>\n'
        "</svg>\n"
    )


ILLUSTRATIONS: dict[str, str] = {
    "empty-vault": illustration_svg(
        "0 0 240 180",
        """
        <path d="M42 96h156v54a8 8 0 0 1-8 8H50a8 8 0 0 1-8-8V96Z"/>
        <path d="M38 78 70 46h100l32 32v18H38V78Z"/>
        <path d="M38 96h56l8 14h36l8-14h56"/>
        <circle cx="120" cy="42" r="13"/>
        <path d="M129 31 147 13"/>
        <path d="m139 21 7 7"/>
        <path d="m145 15 7 7"/>
        <path d="M72 128h40"/>
        <path d="M72 138h22"/>
        """,
        0.6,
    ),
    "no-results": illustration_svg(
        "0 0 240 180",
        """
        <circle cx="106" cy="82" r="42"/>
        <path d="m139 114 34 34"/>
        <path d="M88 82h36"/>
        <path d="M92 70c6-8 18-10 26-4"/>
        <path d="M56 150h128"/>
        """,
        0.55,
    ),
    "no-selection": illustration_svg(
        "0 0 240 180",
        """
        <rect x="66" y="78" width="108" height="76" rx="14"/>
        <path d="M88 78V62a32 32 0 0 1 64 0v16"/>
        <circle cx="120" cy="112" r="7"/>
        <path d="M120 119v14"/>
        <path d="M52 40v10"/>
        <path d="M47 45h10"/>
        <path d="M190 132v10"/>
        <path d="M185 137h10"/>
        """,
        0.5,
    ),
}


def main() -> None:
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    ILLUSTRATION_DIR.mkdir(parents=True, exist_ok=True)
    LOGO_DIR.mkdir(parents=True, exist_ok=True)
    for name, body in ICONS.items():
        (ICON_DIR / f"{name}.svg").write_text(icon_svg(body), encoding="utf-8")
    (ICON_DIR / "check-on-accent.svg").write_text(
        icon_svg('<path d="m5 12.5 4.5 4.5L19 7"/>').replace(STROKE, ACCENT_ON),
        encoding="utf-8",
    )
    for name, svg in ILLUSTRATIONS.items():
        (ILLUSTRATION_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
    (LOGO_DIR / "cipherbox.svg").write_text(logo_icon_svg(), encoding="utf-8")
    (LOGO_DIR / "cipherbox_light.svg").write_text(
        logo_icon_svg(LIGHT_GRADIENTS, "#063D2B"), encoding="utf-8"
    )
    (LOGO_DIR / "cipherbox_monochrome.svg").write_text(
        logo_monochrome_svg("#FFFFFF", "0.78"), encoding="utf-8"
    )
    (LOGO_DIR / "cipherbox_monochrome_black.svg").write_text(
        logo_monochrome_svg("#000000", "0.70"), encoding="utf-8"
    )
    (LOGO_DIR / "cipherbox_full.svg").write_text(logo_full_svg(), encoding="utf-8")
    print(f"Wrote {len(ICONS) + 1} icons to {ICON_DIR}")
    print(f"Wrote {len(ILLUSTRATIONS)} illustrations to {ILLUSTRATION_DIR}")
    print(f"Wrote 5 logo variants to {LOGO_DIR}")


if __name__ == "__main__":
    main()
