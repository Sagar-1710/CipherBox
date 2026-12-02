import json

import pytest

from app.core import totp
from app.core.vault import VaultService
from app.db.database import Database
from app.services import backup

FAST = {"time_cost": 1, "memory_cost": 8192, "parallelism": 1}
PASSWORD = "correct horse battery staple"


def test_export_creates_valid_document(tmp_path):
    db = Database(tmp_path / "vault.db")
    vault = VaultService(db)
    vault.create_vault(PASSWORD, **FAST)
    vault.add_entry("Site", "user", "PLAINTEXT-MARKER-77")

    path = backup.export_backup(db, tmp_path / "backup")
    assert path.suffix == ".cbx"

    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["app"] == "CipherBox"
    assert document["format"] == backup.BACKUP_FORMAT
    assert document["version"] == 1
    assert "payload" in document and "checksum" in document

    # The plaintext password must not appear anywhere in the backup.
    assert "PLAINTEXT-MARKER-77" not in path.read_text(encoding="utf-8")
    db.close()


def test_import_restores_entries_and_settings(tmp_path):
    source_db = Database(tmp_path / "source.db")
    source = VaultService(source_db)
    creation = source.create_vault(PASSWORD, **FAST)
    source.add_entry("Site", "user", "secret", "notes", "Work", True)
    source_db.set_setting("theme", "light")
    path = backup.export_backup(source_db, tmp_path / "backup.cbx")
    source_db.close()

    target_db = Database(tmp_path / "target.db")
    summary = backup.import_backup(target_db, path)
    assert summary["entries"] == 1
    assert target_db.get_setting("theme") == "light"

    target = VaultService(target_db)
    target.unlock(PASSWORD, totp.current_code(creation.totp_secret))
    assert target.entries()[0].password == "secret"
    target_db.close()


def test_corrupted_checksum_is_rejected(tmp_path):
    db = Database(tmp_path / "vault.db")
    vault = VaultService(db)
    vault.create_vault(PASSWORD, **FAST)
    path = backup.export_backup(db, tmp_path / "backup.cbx")

    document = json.loads(path.read_text(encoding="utf-8"))
    document["payload"]["settings"]["tampered"] = "yes"
    path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(backup.BackupError):
        backup.read_backup(path)
    db.close()


def test_foreign_file_is_rejected(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("not a backup", encoding="utf-8")
    with pytest.raises(backup.BackupError):
        backup.read_backup(path)


def test_newer_backup_version_is_rejected(tmp_path):
    db = Database(tmp_path / "vault.db")
    vault = VaultService(db)
    vault.create_vault(PASSWORD, **FAST)
    path = backup.export_backup(db, tmp_path / "backup.cbx")

    document = json.loads(path.read_text(encoding="utf-8"))
    document["version"] = 99
    path.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(backup.BackupError):
        backup.read_backup(path)
    db.close()
