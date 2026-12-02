import os

import pytest

from app.core import crypto


def test_encrypt_decrypt_roundtrip():
    key = os.urandom(32)
    blob = crypto.encrypt_text(key, "s3cret value")
    assert crypto.decrypt_text(key, blob) == "s3cret value"


def test_each_encryption_uses_a_fresh_nonce():
    key = os.urandom(32)
    first = crypto.encrypt_text(key, "same")
    second = crypto.encrypt_text(key, "same")
    assert first.nonce != second.nonce
    assert first.ciphertext != second.ciphertext


def test_wrong_key_is_rejected():
    key = os.urandom(32)
    other = os.urandom(32)
    blob = crypto.encrypt_text(key, "payload")
    with pytest.raises(crypto.CryptoError):
        crypto.decrypt_text(other, blob)


def test_tampered_ciphertext_is_rejected():
    key = os.urandom(32)
    blob = crypto.encrypt_text(key, "payload")
    tampered = bytearray(blob.ciphertext)
    tampered[0] ^= 0xFF
    with pytest.raises(crypto.CryptoError):
        crypto.decrypt(key, crypto.EncryptedBlob(blob.nonce, bytes(tampered)))


def test_aad_is_authenticated():
    key = os.urandom(32)
    blob = crypto.encrypt_text(key, "payload", aad=b"entry")
    with pytest.raises(crypto.CryptoError):
        crypto.decrypt_text(key, blob, aad=b"other")


def test_key_verification_token():
    key = os.urandom(32)
    token = crypto.make_verify_token(key)
    assert crypto.verify_key(key, token)
    assert not crypto.verify_key(os.urandom(32), token)


def test_blob_serialization_roundtrip():
    key = os.urandom(32)
    blob = crypto.encrypt_text(key, "payload")
    restored = crypto.EncryptedBlob.from_bytes(blob.to_bytes())
    assert restored.nonce == blob.nonce
    assert crypto.decrypt_text(key, restored) == "payload"


def test_rejects_bad_key_length():
    with pytest.raises(ValueError):
        crypto.encrypt(b"short", b"data")
