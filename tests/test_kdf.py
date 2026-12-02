import pytest

from app.core import kdf

FAST = kdf.KdfParams(time_cost=1, memory_cost=8192, parallelism=1)


def test_same_password_and_salt_derive_same_key():
    salt = kdf.generate_salt()
    first = kdf.derive_key("correct horse battery staple", salt, FAST)
    second = kdf.derive_key("correct horse battery staple", salt, FAST)
    assert bytes(first) == bytes(second)
    assert len(first) == 32


def test_different_salt_derives_different_key():
    first = kdf.derive_key("password123", kdf.generate_salt(), FAST)
    second = kdf.derive_key("password123", kdf.generate_salt(), FAST)
    assert bytes(first) != bytes(second)


def test_different_password_derives_different_key():
    salt = kdf.generate_salt()
    first = kdf.derive_key("password123", salt, FAST)
    second = kdf.derive_key("password124", salt, FAST)
    assert bytes(first) != bytes(second)


def test_salt_size_and_randomness():
    first = kdf.generate_salt()
    second = kdf.generate_salt()
    assert len(first) == kdf.SALT_SIZE
    assert first != second


def test_empty_password_rejected():
    with pytest.raises(ValueError):
        kdf.derive_key("", kdf.generate_salt(), FAST)


def test_wipe_zeroes_the_buffer():
    buffer = bytearray(b"secret-key-material")
    kdf.wipe(buffer)
    assert buffer == bytearray(len(buffer))


def test_params_roundtrip():
    params = kdf.KdfParams(time_cost=2, memory_cost=16384, parallelism=2)
    assert kdf.KdfParams.from_dict(params.to_dict()) == params
