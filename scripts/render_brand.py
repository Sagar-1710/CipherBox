"""Render the Windows application icon from the flat SVG mark.

Run after scripts/generate_icons.py:

    .venv/Scripts/python.exe scripts/render_brand.py

The 16, 24 and 32 px frames use the simplified keyhole so it stays readable.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGO_DIR = ROOT / "assets" / "logo"

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image  # noqa: E402
from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

ICON_SIZES = (16, 32, 48, 64, 128, 256)
SMALL_SIZES = (16, 32)


def render(svg: Path, size: int) -> Image.Image:
    renderer = QSvgRenderer(str(svg))
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    image = image.convertToFormat(QImage.Format_RGBA8888)
    data = image.constBits().tobytes()
    return Image.frombytes("RGBA", (size, size), data, "raw", "RGBA", image.bytesPerLine())


def main() -> None:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    mark = LOGO_DIR / "cipherbox-mark.svg"
    small = LOGO_DIR / "cipherbox-mark-small.svg"

    frames: list[Image.Image] = []
    for size in ICON_SIZES:
        source = small if size in SMALL_SIZES and small.exists() else mark
        frames.append(render(source, size))

    ico = LOGO_DIR / "cipherbox.ico"
    frames[-1].save(
        ico,
        format="ICO",
        sizes=[(frame.width, frame.height) for frame in frames],
        append_images=frames[:-1],
    )
    print(f"wrote {ico} ({', '.join(str(size) for size in ICON_SIZES)} px)")
    app.quit()


if __name__ == "__main__":
    main()
