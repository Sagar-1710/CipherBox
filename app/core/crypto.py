"""Authenticated encryption helpers built on AES-256-GCM.

Only the ``cryptography`` library is used; no custom cryptography is
implemented here. Every call to :func:`encrypt` generates a fresh random
nonce, which is stored with the ciphertext.
"""

from __future__ import annotations

import hmac
import os
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE_SIZE = 12  # 96-bit nonce, the recommended size for GCM
KEY_SIZE = 32  # 256-bit key

# A fixed, non-secret string encrypted with the vault key. Being able to
# decrypt it proves that the derived key is correct.
VERIFY_TOKEN_PLAINTEXT = b"cipherbox.verify.v1"


class CryptoError(Exception):
    """Raised when ciphertext cannot be decrypted (wrong key or tampering)."""


@dataclass(frozen=True)
class EncryptedBlob:
    """A nonce and its matching ciphertext (which includes the GCM tag)."""

    nonce: bytes
    ciphertext: bytes

    def to_bytes(self) -> bytes:
        """Serialize as ``nonce || ciphertext`` for storage in one column."""
        return self.nonce + self.ciphertext

    @classmethod
    def from_bytes(cls, blob: bytes) -> "EncryptedBlob":
        if len(blob) <= NONCE_SIZE:
            raise CryptoError("Encrypted blob is too short.")
        return cls(nonce=blob[:NONCE_SIZE], ciphertext=blob[NONCE_SIZE:])


def _cipher(key: bytes | bytearray) -> AESGCM:
    raw = bytes(key)
    if len(raw) != KEY_SIZE:
        raise ValueError("AES-256-GCM requires a 32-byte key.")
    return AESGCM(raw)


def encrypt(
    key: bytes | bytearray,
    plaintext: bytes,
    aad: bytes | None = None,
) -> EncryptedBlob:
    """Encrypt bytes with AES-256-GCM and a fresh random nonce."""
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = _cipher(key).encrypt(nonce, plaintext, aad)
    return EncryptedBlob(nonce=nonce, ciphertext=ciphertext)


def decrypt(
    key: bytes | bytearray,
    blob: EncryptedBlob,
    aad: bytes | None = None,
) -> bytes:
    """Decrypt and authenticate a blob, raising :class:`CryptoError` on failure."""
    try:
        return _cipher(key).decrypt(blob.nonce, blob.ciphertext, aad)
    except InvalidTag as exc:
        raise CryptoError("Authentication failed: wrong key or tampered data.") from exc


def encrypt_text(
    key: bytes | bytearray,
    text: str,
    aad: bytes | None = None,
) -> EncryptedBlob:
    return encrypt(key, text.encode("utf-8"), aad=aad)


def decrypt_text(
    key: bytes | bytearray,
    blob: EncryptedBlob,
    aad: bytes | None = None,
) -> str:
    try:
        return decrypt(key, blob, aad=aad).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CryptoError("Decrypted data is not valid UTF-8.") from exc


def make_verify_token(key: bytes | bytearray) -> bytes:
    """Create a token that proves a derived key is correct at unlock time."""
    return encrypt(key, VERIFY_TOKEN_PLAINTEXT).to_bytes()


def verify_key(key: bytes | bytearray, token: bytes) -> bool:
    """Return True if ``key`` decrypts the stored verification token."""
    try:
        plaintext = decrypt(key, EncryptedBlob.from_bytes(token))
    except CryptoError:
        return False
    return hmac.compare_digest(plaintext, VERIFY_TOKEN_PLAINTEXT)
