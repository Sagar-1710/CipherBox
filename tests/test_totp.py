from app.core import totp


def test_current_code_verifies():
    secret = totp.generate_secret()
    assert totp.verify_code(secret, totp.current_code(secret))


def test_wrong_code_fails():
    secret = totp.generate_secret()
    assert not totp.verify_code(secret, "000000")
    assert not totp.verify_code(secret, "12345")
    assert not totp.verify_code(secret, "")


def test_code_formatting_is_tolerated():
    secret = totp.generate_secret()
    code = totp.current_code(secret)
    spaced = f"{code[:3]} {code[3:]}"
    assert totp.verify_code(secret, spaced)


def test_provisioning_uri_contains_issuer_and_secret():
    secret = totp.generate_secret()
    uri = totp.provisioning_uri(secret, "vault")
    assert uri.startswith("otpauth://totp/")
    assert "CipherBox" in uri
    assert secret in uri


def test_recovery_codes_are_unique_and_well_formed():
    codes = totp.generate_recovery_codes()
    assert len(codes) == totp.RECOVERY_CODE_COUNT
    assert len(set(codes)) == len(codes)
    for code in codes:
        assert len(code) == 9
        assert code[4] == "-"


def test_recovery_codes_hash_and_verify():
    codes = totp.generate_recovery_codes(3)
    hashes = [totp.hash_recovery_code(code) for code in codes]
    index = totp.verify_recovery_code(codes[1].lower(), hashes)
    assert index == 1
    assert totp.verify_recovery_code("AAAA-AAAA", hashes) is None


def test_recovery_hash_never_contains_plaintext():
    code = totp.generate_recovery_codes(1)[0]
    digest = totp.hash_recovery_code(code)
    assert code not in digest
    assert code.replace("-", "") not in digest
