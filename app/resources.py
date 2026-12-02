"""Path helpers that also work inside a PyInstaller bundle."""

from __future__ import annotations

import sys
from pathlib import Path


def resource_root() -> Path:
    """Root folder containing bundled assets.

    PyInstaller unpacks data files into ``sys._MEIPASS`` at runtime, while a
    normal source checkout keeps them next to this package.
    """
    bundled = getattr(sys, "_MEIPASS", None)
    if bundled:
        return Path(bundled)
    return Path(__file__).resolve().parent.parent


def resource_path(*parts: str) -> Path:
    """Build an absolute path to a bundled resource."""
    return resource_root().joinpath(*parts)


def icon_path(name: str) -> Path:
    return resource_path("assets", "icons", f"{name}.svg")


def illustration_path(name: str) -> Path:
    return resource_path("assets", "illustrations", f"{name}.svg")


def logo_path(name: str = "cipherbox") -> Path:
    return resource_path("assets", "logo", f"{name}.svg")
