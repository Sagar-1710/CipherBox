"""Time-based one-time passwords (TOTP) and recovery codes."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets

import pyotp

ISSUER = "CipherBox"
RECOVERY_CODE_COUNT = 10
RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no look-alike letters
RECOVERY_GROUP = 4


def generate_secret() -> str:
    """Generate a new Base32 TOTP secret (160 bits)."""
    return pyotp.random_base32()


def provisioning_uri(secret: str, account_name: str = "vault") -> str:
    """Build the ``otpauth://`` URI encoded in the setup QR code."""
    return pyotp.TOTP(secret).provisioning_uri(name=account_name, issuer_name=ISSUER)


def normalize_code(code: str) -> str:
    """Remove spaces and dashes from a 6-digit code."""
    return re.sub(r"\D", "", code or "")


def verify_code(secret: str, code: str, valid_window: int = 1) -> bool:
    """Verify a 6-digit TOTP code.

    ``valid_window=1`` tolerates one 30-second step of clock drift.
    """
    cleaned = normalize_code(code)
    if len(cleaned) != 6:
        return False
    try:
        return bool(pyotp.TOTP(secret).verify(cleaned, valid_window=valid_window))
    except (ValueError, TypeError):
        return False


def current_code(secret: str) -> str:
    """Return the current code. Used by tests and diagnostics, never logged."""
    return pyotp.TOTP(secret).now()


def generate_recovery_codes(count: int = RECOVERY_CODE_COUNT) -> list[str]:
    """Generate human-friendly one-time codes such as ``K7QF-2M9P``."""
    codes: list[str] = []
    while len(codes) < count:
        raw = "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(RECOVERY_GROUP * 2))
        code = f"{raw[:RECOVERY_GROUP]}-{raw[RECOVERY_GROUP:]}"
        if code not in codes:
            codes.append(code)
    return codes


def _normalize_recovery_code(code: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (code or "").upper())


def hash_recovery_code(code: str) -> str:
    """Hash a recovery code for storage.

    Codes carry about 50 bits of entropy, so a plain SHA-256 digest is
    sufficient here and keeps unlock fast. The code itself is never stored.
    """
    normalized = _normalize_recovery_code(code)
    payload = f"cipherbox.recovery.v1:{normalized}".encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def verify_recovery_code(code: str, stored_hashes: list[str]) -> int | None:
    """Return the index of a matching unused recovery code, or ``None``."""
    candidate = hash_recovery_code(code)
    for index, stored in enumerate(stored_hashes):
        if hmac.compare_digest(candidate, stored):
            return index
    return None
