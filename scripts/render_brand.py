"""Render brand PNG previews and the multi-size Windows application icon.

Run after scripts/generate_icons.py:

    .venv/Scripts/python.exe scripts/render_brand.py

Uses Qt's SVG renderer for the mark and Pillow for the .ico container.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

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
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

LOGO_DIR = ROOT / "assets" / "logo"
ACCENT = QColor("#6C63FF")
TEXT = QColor("#F3F4F6")
MUTED = QColor("#9CA3AF")
BG = QColor("#0F1117")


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
            sizes=[(16, 16), (32, 32), (48, 48), (256, 256)],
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
    painter.setPen(QColor("#2A2F3E"))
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
    painter.setPen(ACCENT)
    painter.drawText(340 + metrics.horizontalAdvance("Cipher"), 212, "Box")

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
