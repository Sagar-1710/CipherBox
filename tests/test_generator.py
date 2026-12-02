import string

import pytest

from app.core.generator import (
    GeneratorOptions,
    estimate_entropy,
    generate_password,
    rate_strength,
    strength_for,
)


def test_default_password_has_requested_length_and_classes():
    password = generate_password(GeneratorOptions(length=24))
    assert len(password) == 24
    assert any(ch.islower() for ch in password)
    assert any(ch.isupper() for ch in password)
    assert any(ch.isdigit() for ch in password)
    assert any(ch in "!@#$%^&*()-_=+[]{};:,.?/|~" for ch in password)


def test_length_is_enforced():
    password = generate_password(
        GeneratorOptions(length=8, lowercase=False, uppercase=False, digits=True, symbols=False)
    )
    assert len(password) == 8
    assert all(ch in string.digits for ch in password)


def test_avoid_ambiguous_characters():
    options = GeneratorOptions(length=64, avoid_ambiguous=True)
    password = generate_password(options)
    assert not any(ch in "Il1O0o" for ch in password)


def test_pool_too_small_raises():
    with pytest.raises(ValueError):
        generate_password(
            GeneratorOptions(
                lowercase=False, uppercase=False, digits=False, symbols=False
            )
        )


def test_passwords_are_unique():
    assert generate_password() != generate_password()


def test_entropy_and_strength():
    assert estimate_entropy("") == 0
    weak = estimate_entropy("1234")
    strong = estimate_entropy(generate_password(GeneratorOptions(length=20)))
    assert strong > weak
    assert rate_strength(strong)[0] == 4
    score, label, entropy = strength_for("Tr0ub4dor&3-Secure")
    assert 0 <= score <= 4
    assert label in ("Weak", "Fair", "Good", "Strong", "Excellent")
    assert entropy > 0
