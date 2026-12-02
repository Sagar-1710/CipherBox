"""Key derivation with Argon2id.

The master password is never stored. It is stretched with Argon2id into a
32-byte (256-bit) key that is used directly by AES-256-GCM.
"""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from typing import Any

from argon2.low_level import Type, hash_secret_raw

SALT_SIZE = 16
KEY_SIZE = 32


@dataclass(frozen=True)
class KdfParams:
    """Argon2id parameters stored alongside the vault salt.

    Defaults follow the OWASP recommendation (19 MiB is the minimum; we use
    64 MiB for a desktop application).
    """

    time_cost: int = 3
    memory_cost: int = 65536  # KiB, i.e. 64 MiB
    parallelism: int = 4
    key_len: int = KEY_SIZE

    def to_dict(self) -> dict[str, int]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "KdfParams":
        return cls(
            time_cost=int(data.get("time_cost", 3)),
            memory_cost=int(data.get("memory_cost", 65536)),
            parallelism=int(data.get("parallelism", 4)),
            key_len=int(data.get("key_len", KEY_SIZE)),
        )


def generate_salt(size: int = SALT_SIZE) -> bytes:
    """Generate a cryptographically secure random salt."""
    return os.urandom(size)


def derive_key(
    password: str,
    salt: bytes,
    params: KdfParams | None = None,
) -> bytearray:
    """Derive a 256-bit key from a master password and salt.

    Returns a ``bytearray`` so the caller can wipe it from memory on lock.
    """
    if not password:
        raise ValueError("Master password must not be empty.")
    if len(salt) < 8:
        raise ValueError("Salt is too short.")

    params = params or KdfParams()
    raw = hash_secret_raw(
        secret=password.encode("utf-8"),
        salt=salt,
        time_cost=params.time_cost,
        memory_cost=params.memory_cost,
        parallelism=params.parallelism,
        hash_len=params.key_len,
        type=Type.ID,
    )
    return bytearray(raw)


def wipe(buffer: bytearray | None) -> None:
    """Best-effort zeroing of sensitive key material.

    Python cannot guarantee that no copy of the key exists elsewhere in
    memory, but overwriting the buffer we control limits its lifetime.
    """
    if not buffer:
        return
    for index in range(len(buffer)):
        buffer[index] = 0
