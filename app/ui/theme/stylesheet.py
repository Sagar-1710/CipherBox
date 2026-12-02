"""Build the application stylesheet from styles.qss and the design tokens."""

from __future__ import annotations

from pathlib import Path

from app.resources import icon_path
from app.ui.theme.colors import Palette
from app.ui.theme.tokens import RADIUS

_QSS_PATH = Path(__file__).with_name("styles.qss")


def make_stylesheet(active: Palette) -> str:
    text = _QSS_PATH.read_text(encoding="utf-8")
    for token, value in active.tokens().items():
        text = text.replace(token, value)
    for name, value in RADIUS.items():
        text = text.replace(f"%RADIUS_{name.upper()}%", str(value))
    # Icon URLs need forward slashes even on Windows.
    check_name = "check-on-accent" if active.name == "dark" else "check"
    text = text.replace("%CHECK_ICON%", icon_path(check_name).as_posix())
    text = text.replace("%CHEVRON_DOWN%", icon_path("chevron-down").as_posix())
    return text
