from app.db.database import Database


def test_meta_roundtrip(tmp_path):
    db = Database(tmp_path / "test.db")
    assert db.get_meta("missing") is None
    assert not db.has_vault()
    db.set_meta("salt", b"\x00\x01\x02")
    assert db.get_meta("salt") == b"\x00\x01\x02"
    db.set_meta_text("note", "hello")
    assert db.get_meta_text("note") == "hello"
    assert db.has_vault()
    db.close()


def test_entry_crud(tmp_path):
    db = Database(tmp_path / "test.db")
    entry_id = db.insert_entry(b"nonce", b"ciphertext")
    row = db.get_entry_row(entry_id)
    assert bytes(row["nonce"]) == b"nonce"
    assert db.count_entries() == 1

    db.update_entry(entry_id, b"new-nonce", b"new-ciphertext")
    assert bytes(db.get_entry_row(entry_id)["ciphertext"]) == b"new-ciphertext"

    db.delete_entry(entry_id)
    assert db.count_entries() == 0
    db.close()


def test_settings(tmp_path):
    db = Database(tmp_path / "test.db")
    assert db.get_setting("theme", "dark") == "dark"
    db.set_setting("theme", "light")
    assert db.get_setting("theme") == "light"
    db.set_setting("theme", "dark")
    assert db.all_settings() == {"theme": "dark"}
    db.close()


def test_snapshot_restore(tmp_path):
    db = Database(tmp_path / "test.db")
    db.set_meta("salt", b"salt")
    db.set_setting("theme", "light")
    db.insert_entry(b"nonce", b"ciphertext")
    snapshot = db.snapshot()

    db.restore({"meta": {}, "entries": [], "settings": {}})
    assert db.count_entries() == 0
    assert db.get_meta("salt") is None

    db.restore(snapshot)
    assert db.count_entries() == 1
    assert db.get_meta("salt") == b"salt"
    assert db.get_setting("theme") == "light"
    db.close()
