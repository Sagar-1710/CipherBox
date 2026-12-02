"""Cryptographically secure password generation and strength estimation."""

from __future__ import annotations

import math
import secrets
import string
from dataclasses import dataclass

SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?/|~"
AMBIGUOUS = "Il1O0o"

STRENGTH_LABELS = ("Weak", "Fair", "Good", "Strong", "Excellent")


@dataclass(frozen=True)
class GeneratorOptions:
    length: int = 20
    lowercase: bool = True
    uppercase: bool = True
    digits: bool = True
    symbols: bool = True
    avoid_ambiguous: bool = False


def _pools(options: GeneratorOptions) -> list[str]:
    """Build the selected character pools, honouring the ambiguous filter."""
    pools: list[str] = []
    if options.lowercase:
        pools.append(string.ascii_lowercase)
    if options.uppercase:
        pools.append(string.ascii_uppercase)
    if options.digits:
        pools.append(string.digits)
    if options.symbols:
        pools.append(SYMBOLS)
    if options.avoid_ambiguous:
        pools = ["".join(ch for ch in pool if ch not in AMBIGUOUS) for pool in pools]
    return [pool for pool in pools if pool]


def generate_password(options: GeneratorOptions | None = None) -> str:
    """Generate a password containing at least one character per selected class."""
    options = options or GeneratorOptions()
    pools = _pools(options)
    if not pools:
        raise ValueError("Select at least one character type.")

    length = max(int(options.length), len(pools))
    combined = "".join(pools)
    characters = [secrets.choice(pool) for pool in pools]
    while len(characters) < length:
        characters.append(secrets.choice(combined))

    secrets.SystemRandom().shuffle(characters)
    return "".join(characters)


def estimate_entropy(password: str) -> float:
    """Estimate password entropy in bits from its length and character classes."""
    if not password:
        return 0.0
    pool = 0
    if any(ch.islower() for ch in password):
        pool += 26
    if any(ch.isupper() for ch in password):
        pool += 26
    if any(ch.isdigit() for ch in password):
        pool += 10
    if any(not ch.isalnum() for ch in password):
        pool += len(SYMBOLS)
    pool = max(pool, 1)
    return len(password) * math.log2(pool)


def rate_strength(entropy_bits: float) -> tuple[int, str]:
    """Map entropy to a 0-4 score and a short label."""
    if entropy_bits < 40:
        return 0, STRENGTH_LABELS[0]
    if entropy_bits < 60:
        return 1, STRENGTH_LABELS[1]
    if entropy_bits < 80:
        return 2, STRENGTH_LABELS[2]
    if entropy_bits < 100:
        return 3, STRENGTH_LABELS[3]
    return 4, STRENGTH_LABELS[4]


def strength_for(password: str) -> tuple[int, str, float]:
    """Convenience helper returning score, label and entropy."""
    entropy = estimate_entropy(password)
    score, label = rate_strength(entropy)
    return score, label, entropy
