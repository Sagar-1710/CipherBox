"""Render brand PNG previews and the multi-size Windows application icon.

Run after scripts/generate_icons.py:

    .venv/Scripts/python.exe scripts/render_brand.py

Uses Qt's SVG renderer for the mark and Pillow for the .ico container.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# The Windows platform plugin provides real font families for the preview;
# the offscreen plugin has no fonts and renders the wordmark as boxes.
if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "windows")
else:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QFont,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

LOGO_DIR = ROOT / "assets" / "logo"
ACCENT = QColor("#34D399")
ACCENT_2 = QColor("#BEF264")
TEXT = QColor("#F2F5F3")
MUTED = QColor("#9AA7A0")
BG = QColor("#0B0D0C")
BORDER = QColor("#232927")
ICO_SIZES = [16, 32, 48, 64, 128, 256]


def render_svg(svg_path: Path, size: int) -> QImage:
    renderer = QSvgRenderer(str(svg_path))
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return image


def save_icon_png() -> None:
    image = render_svg(LOGO_DIR / "cipherbox.svg", 512)
    image.save(str(LOGO_DIR / "cipherbox.png"))


def save_ico() -> None:
    source = render_svg(LOGO_DIR / "cipherbox.svg", 256)
    source.save(str(LOGO_DIR / "cipherbox_256.png"))
    with Image.open(LOGO_DIR / "cipherbox_256.png") as image:
        image.save(
            LOGO_DIR / "cipherbox.ico",
            sizes=[(size, size) for size in ICO_SIZES],
        )
    (LOGO_DIR / "cipherbox_256.png").unlink(missing_ok=True)


def save_logo_preview() -> None:
    width, height = 1200, 360
    image = QImage(width, height, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)

    card = QPainterPath()
    card.addRoundedRect(QRectF(0, 0, width, height), 32, 32)
    painter.fillPath(card, BG)
    painter.setPen(BORDER)
    painter.drawPath(card)

    renderer = QSvgRenderer(str(LOGO_DIR / "cipherbox.svg"))
    renderer.render(painter, QRectF(90, 80, 200, 200))

    font = QFont("Inter")
    if not font.exactMatch():
        font = QFont("Segoe UI Variable")
    if not font.exactMatch():
        font = QFont("Segoe UI")
    font.setPixelSize(112)
    font.setWeight(QFont.Bold)
    painter.setFont(font)
    painter.setPen(TEXT)
    painter.drawText(340, 212, "Cipher")
    metrics = painter.fontMetrics()
    box = QPainterPath()
    box_x = 340.0 + metrics.horizontalAdvance("Cipher")
    box.addText(box_x, 212.0, font, "Box")
    gradient = QLinearGradient(box_x, 150.0, 760.0, 240.0)
    gradient.setColorAt(0.0, ACCENT)
    gradient.setColorAt(1.0, ACCENT_2)
    painter.fillPath(box, gradient)

    caption = QFont(font)
    caption.setPixelSize(26)
    caption.setWeight(QFont.Normal)
    painter.setFont(caption)
    painter.setPen(MUTED)
    painter.drawText(344, 264, "Encrypted password vault for Windows")

    painter.end()
    image.save(str(LOGO_DIR / "cipherbox-logo-preview.png"))


def main() -> None:
    app = QGuiApplication(sys.argv)  # noqa: F841
    save_icon_png()
    save_ico()
    save_logo_preview()
    print("Rendered cipherbox.png, cipherbox.ico and cipherbox-logo-preview.png")


if __name__ == "__main__":
    main()
