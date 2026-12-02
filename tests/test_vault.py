import json

import pytest

from app.core import totp
from app.core.vault import (
    InvalidPasswordError,
    InvalidRecoveryCodeError,
    InvalidTotpError,
    VaultAlreadyExistsError,
    VaultCorruptionError,
    VaultLockedError,
    VaultService,
)
from app.db.database import Database

FAST = {"time_cost": 1, "memory_cost": 8192, "parallelism": 1}
PASSWORD = "correct horse battery staple"


@pytest.fixture()
def db(tmp_path):
    database = Database(tmp_path / "vault.db")
    yield database
    database.close()


@pytest.fixture()
def unlocked(db):
    vault = VaultService(db)
    creation = vault.create_vault(PASSWORD, **FAST)
    vault._test_secret = creation.totp_secret  # used only by the tests
    yield vault
    vault.lock()


def make_vault(db):
    vault = VaultService(db)
    creation = vault.create_vault(PASSWORD, **FAST)
    return vault, creation


def test_create_vault_stores_metadata(unlocked, db):
    assert unlocked.is_unlocked
    assert db.has_vault()
    assert db.get_meta("salt") is not None
    assert db.get_meta("verify_token") is not None
    assert unlocked.count() == 0


def test_create_vault_twice_fails(unlocked):
    with pytest.raises(VaultAlreadyExistsError):
        unlocked.create_vault("another password", **FAST)


def test_create_requires_minimum_password_length(db):
    vault = VaultService(db)
    with pytest.raises(ValueError):
        vault.create_vault("short", **FAST)


def test_creation_returns_usable_totp_and_recovery_codes(db):
    vault, creation = make_vault(db)
    assert totp.verify_code(creation.totp_secret, totp.current_code(creation.totp_secret))
    assert len(creation.recovery_codes) == 10
    assert creation.provisioning_uri.startswith("otpauth://")
    assert vault.remaining_recovery_codes() == 10


def test_entry_crud(unlocked):
    entry = unlocked.add_entry(
        "Example", "alice@example.com", "p@ssw0rd!", "some notes", "Work", True
    )
    assert entry.id is not None
    assert unlocked.count() == 1
    assert unlocked.entries()[0].site == "Example"

    entry.site = "Example Updated"
    entry.password = "new-secret"
    unlocked.update_entry(entry)
    assert unlocked.get_entry(entry.id).password == "new-secret"

    unlocked.delete_entry(entry.id)
    assert unlocked.count() == 0


def test_add_entry_requires_site(unlocked):
    with pytest.raises(ValueError):
        unlocked.add_entry("   ")


def test_search_and_filters(unlocked):
    unlocked.add_entry("GitHub", "alice", "x", "code", "Work", True)
    unlocked.add_entry("Gmail", "alice@gmail.com", "y", "", "Personal", False)
    unlocked.add_entry("Bank", "alice", "z", "savings", "Finance", False)

    assert len(unlocked.search("git")) == 1
    assert len(unlocked.search("alice")) == 3
    assert len(unlocked.search("")) == 3
    assert [e.site for e in unlocked.search("", category="Work")] == ["GitHub"]
    assert [e.site for e in unlocked.search("", favorites_only=True)] == ["GitHub"]


def test_favorites_sort_first(unlocked):
    unlocked.add_entry("Alpha", "", "", "", "General", False)
    unlocked.add_entry("Zulu", "", "", "", "General", True)
    assert unlocked.entries()[0].site == "Zulu"


def test_unlock_with_password_and_totp(db):
    vault, creation = make_vault(db)
    vault.lock()
    result = vault.unlock(PASSWORD, totp.current_code(creation.totp_secret))
    assert not result.used_recovery_code
    assert result.remaining_recovery_codes == 10
    assert vault.is_unlocked


def test_wrong_password_rejected(db):
    vault, creation = make_vault(db)
    vault.lock()
    with pytest.raises(InvalidPasswordError):
        vault.unlock("wrong password", totp.current_code(creation.totp_secret))
    assert not vault.is_unlocked


def test_wrong_totp_rejected(db):
    vault, creation = make_vault(db)
    vault.lock()
    with pytest.raises(InvalidTotpError):
        vault.unlock(PASSWORD, "000000")
    assert not vault.is_unlocked


def test_missing_totp_rejected(db):
    vault, creation = make_vault(db)
    vault.lock()
    with pytest.raises(InvalidTotpError):
        vault.unlock(PASSWORD, "")
    assert not vault.is_unlocked


def test_recovery_code_unlocks_and_is_consumed(db):
    vault, creation = make_vault(db)
    code = creation.recovery_codes[4]
    vault.lock()

    result = vault.unlock(PASSWORD, recovery_code=code)
    assert result.used_recovery_code
    assert result.remaining_recovery_codes == 9
    vault.lock()

    with pytest.raises(InvalidRecoveryCodeError):
        vault.unlock(PASSWORD, recovery_code=code)


def test_invalid_recovery_code_rejected(db):
    vault, creation = make_vault(db)
    vault.lock()
    with pytest.raises(InvalidRecoveryCodeError):
        vault.unlock(PASSWORD, recovery_code="AAAA-AAAA")
    assert not vault.is_unlocked


def test_entries_survive_relock(db):
    vault, creation = make_vault(db)
    vault.add_entry("Site", "user", "secret", "notes", "Work", True)
    vault.lock()
    assert vault.entries.__self__  # service object still usable
    with pytest.raises(VaultLockedError):
        vault.entries()

    vault.unlock(PASSWORD, totp.current_code(creation.totp_secret))
    entry = vault.entries()[0]
    assert entry.password == "secret"
    assert entry.favorite is True


def test_lock_drops_key_and_entries(db):
    vault, creation = make_vault(db)
    vault.add_entry("Site", "", "secret")
    vault.lock()
    assert not vault.is_unlocked
    with pytest.raises(VaultLockedError):
        vault.entries()


def test_change_master_password(db):
    vault, creation = make_vault(db)
    vault.add_entry("Site", "user", "secret", "", "Work", True)
    vault.change_master_password(PASSWORD, "a-brand-new-password")
    assert vault.is_unlocked
    assert vault.entries()[0].password == "secret"
    vault.lock()

    with pytest.raises(InvalidPasswordError):
        vault.unlock(PASSWORD, totp.current_code(creation.totp_secret))

    vault.unlock("a-brand-new-password", totp.current_code(creation.totp_secret))
    assert vault.entries()[0].password == "secret"


def test_change_master_password_requires_current_password(db):
    vault, _ = make_vault(db)
    with pytest.raises(InvalidPasswordError):
        vault.change_master_password("wrong", "another-password")


def test_change_master_password_reencrypts_with_new_nonces(db):
    vault, _ = make_vault(db)
    vault.add_entry("Site", "", "secret")
    before = db.list_entry_rows()[0]["nonce"]
    vault.change_master_password(PASSWORD, "another-password")
    after = db.list_entry_rows()[0]["nonce"]
    assert bytes(before) != bytes(after)


def test_tampered_entry_is_detected_on_unlock(db):
    vault, creation = make_vault(db)
    vault.add_entry("Site", "", "secret")
    rows = db.list_entry_rows()
    ciphertext = bytearray(bytes(rows[0]["ciphertext"]))
    ciphertext[0] ^= 0xFF
    db.update_entry(rows[0]["id"], bytes(rows[0]["nonce"]), bytes(ciphertext))
    vault.lock()

    with pytest.raises(VaultCorruptionError):
        vault.unlock(PASSWORD, totp.current_code(creation.totp_secret))
    assert not vault.is_unlocked


def test_plaintext_never_reaches_disk(db, tmp_path):
    vault, _ = make_vault(db)
    marker = "PLAINTEXT-MARKER-9f3a"
    vault.add_entry("Site", marker, marker, marker)
    vault.lock()
    db.close()

    raw = b""
    for path in (tmp_path / "vault.db", tmp_path / "vault.db-wal"):
        if path.exists():
            raw += path.read_bytes()
    assert marker.encode() not in raw


def test_regenerate_recovery_codes_invalidates_old_ones(db):
    vault, creation = make_vault(db)
    old_code = creation.recovery_codes[0]
    new_codes = vault.regenerate_recovery_codes()
    assert len(new_codes) == 10
    vault.lock()

    with pytest.raises(InvalidRecoveryCodeError):
        vault.unlock(PASSWORD, recovery_code=old_code)
    vault.unlock(PASSWORD, recovery_code=new_codes[0])
    assert vault.is_unlocked


def test_export_and_import_backup(db, tmp_path):
    vault, creation = make_vault(db)
    vault.add_entry("Site", "user", "secret", "", "Work", True)
    backup_path = vault.export_backup(tmp_path / "backup.cbx")
    assert backup_path.exists()

    vault.add_entry("Second", "user2", "secret2")
    assert vault.count() == 2
    vault.lock()
    assert vault.import_backup(backup_path) == 1
    vault.unlock(PASSWORD, totp.current_code(creation.totp_secret))
    assert [e.site for e in vault.entries()] == ["Site"]


def test_verify_master_password_without_unlocking(db):
    vault, _ = make_vault(db)
    vault.lock()
    assert vault.verify_master_password(PASSWORD)
    assert not vault.verify_master_password("wrong password")
    assert not vault.is_unlocked


def test_verify_totp_and_provisioning_uri(unlocked):
    assert unlocked.verify_totp(totp.current_code(unlocked.get_totp_secret()))
    assert not unlocked.verify_totp("000000")
    assert unlocked.get_provisioning_uri().startswith("otpauth://totp/")


def test_categories_are_sorted(unlocked):
    unlocked.add_entry("A", category="Work")
    unlocked.add_entry("B", category="Personal")
    unlocked.add_entry("C", category="Finance")
    assert unlocked.categories() == ["Finance", "Personal", "Work"]


def test_toggle_favorite(unlocked):
    entry = unlocked.add_entry("Site")
    assert unlocked.toggle_favorite(entry.id).favorite is True
    assert unlocked.get_entry(entry.id).favorite is True
    assert unlocked.toggle_favorite(entry.id).favorite is False


def test_import_requires_locked_vault(db, tmp_path):
    vault, _ = make_vault(db)
    backup_path = vault.export_backup(tmp_path / "backup.cbx")
    with pytest.raises(Exception):
        vault.import_backup(backup_path)
