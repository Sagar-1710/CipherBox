"""Motion helpers honouring the Windows animation preference."""

from __future__ import annotations

import sys
from functools import lru_cache

from app.ui.theme.tokens import MOTION


@lru_cache(maxsize=1)
def reduce_motion() -> bool:
    """True when Windows is set to reduce animations."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        enabled = ctypes.c_int(1)
        # SPI_GETCLIENTAREAANIMATION = 0x1042
        ok = ctypes.windll.user32.SystemParametersInfoW(
            0x1042, 0, ctypes.byref(enabled), 0
        )
        if not ok:
            return False
        return not bool(enabled.value)
    except Exception:
        return False


def duration(name: str = "normal") -> int:
    """Milliseconds for a named motion step, zero when motion is reduced."""
    if reduce_motion():
        return 0
    return int(MOTION.get(name, MOTION["normal"]))


def slide() -> int:
    """Panel slide distance in pixels, zero when motion is reduced."""
    if reduce_motion():
        return 0
    return int(MOTION["slide"])
