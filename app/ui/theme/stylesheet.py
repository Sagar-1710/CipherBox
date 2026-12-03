"""Build the application stylesheet from the single QSS template."""

from __future__ import annotations

from pathlib import Path

from app.resources import icon_path
from app.ui.theme.colors import Palette
from app.ui.theme.tokens import QR_INK, QR_PAPER

_QSS_PATH = Path(__file__).with_name("styles.qss")


def make_stylesheet(active: Palette) -> str:
    text = _QSS_PATH.read_text(encoding="utf-8")
    for token, value in sorted(active.tokens().items(), key=lambda item: -len(item[0])):
        text = text.replace(token, value)
    # Icon URLs need forward slashes even on Windows.
    check = "check-on-accent-dark" if active.is_dark else "check-on-accent"
    text = text.replace("%CHECK_ICON%", icon_path(check).as_posix())
    text = text.replace("%CHEVRON_DOWN%", icon_path("chevron-down-muted").as_posix())
    text = text.replace("%QR_INK%", QR_INK)
    text = text.replace("%QR_PAPER%", QR_PAPER)
    text = text.replace("%SERIF_FAMILY%", "Newsreader")
    text = text.replace("%UI_FAMILY%", "Inter")
    text = text.replace("%MONO_FAMILY%", "JetBrains Mono")
    return text
