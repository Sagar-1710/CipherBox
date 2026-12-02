"""High-level vault operations: create, unlock, lock and manage entries.

This module knows nothing about the UI. The AES key lives here in a
``bytearray`` only while the vault is unlocked and is zeroed on :meth:`lock`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.core import crypto, generator, kdf, totp
from app.db.database import (
    META_KDF,
    META_RECOVERY_CODES,
    META_SALT,
    META_TOTP_SECRET,
    META_VERIFY_TOKEN,
    META_VERSION,
    Database,
    decode_json,
    encode_json,
    utc_now,
)
from app.db.models import DEFAULT_CATEGORY, Entry


class VaultError(Exception):
    """Base class for vault errors with user-safe messages."""


class VaultNotFoundError(VaultError):
    pass


class VaultAlreadyExistsError(VaultError):
    pass


class VaultLockedError(VaultError):
    pass


class InvalidPasswordError(VaultError):
    pass


class InvalidTotpError(VaultError):
    pass


class InvalidRecoveryCodeError(VaultError):
    pass


class VaultCorruptionError(VaultError):
    pass


ENTRY_AAD = b"cipherbox.entry.v1"
TOTP_AAD = b"cipherbox.totp.v1"
MIN_MASTER_PASSWORD_LENGTH = 8


@dataclass
class VaultCreation:
    """Values the setup screens need, in plaintext, exactly once."""

    totp_secret: str
    provisioning_uri: str
    recovery_codes: list[str]


@dataclass
class UnlockResult:
    used_recovery_code: bool
    remaining_recovery_codes: int


class VaultService:
    """Owns the encryption key and the in-memory decrypted entry list."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self._key: bytearray | None = None
        self._entries: list[Entry] = []

    # ------------------------------------------------------------- state
    @property
    def is_unlocked(self) -> bool:
        return self._key is not None

    def has_vault(self) -> bool:
        return self.db.has_vault()

    def _require_unlocked(self) -> bytearray:
        if self._key is None:
            raise VaultLockedError("The vault is locked.")
        return self._key

    # ------------------------------------------------------------ create
    def create_vault(
        self,
        master_password: str,
        *,
        time_cost: int = 3,
        memory_cost: int = 65536,
        parallelism: int = 4,
    ) -> VaultCreation:
        """Create a brand new vault and leave it unlocked."""
        if self.db.has_vault():
            raise VaultAlreadyExistsError("A vault already exists in this file.")
        if len(master_password) < MIN_MASTER_PASSWORD_LENGTH:
            raise ValueError(
                f"Master password must be at least {MIN_MASTER_PASSWORD_LENGTH} characters."
            )

        params = kdf.KdfParams(
            time_cost=time_cost,
            memory_cost=memory_cost,
            parallelism=parallelism,
        )
        salt = kdf.generate_salt()
        key = kdf.derive_key(master_password, salt, params)
        verify_token = crypto.make_verify_token(key)

        secret = totp.generate_secret()
        secret_blob = crypto.encrypt_text(key, secret, aad=TOTP_AAD).to_bytes()

        recovery_codes = totp.generate_recovery_codes()
        hashes = [totp.hash_recovery_code(code) for code in recovery_codes]

        with self.db.transaction():
            self.db.set_meta(META_VERSION, b"1")
            self.db.set_meta(META_SALT, salt)
            self.db.set_meta(META_KDF, encode_json(params.to_dict()))
            self.db.set_meta(META_VERIFY_TOKEN, verify_token)
            self.db.set_meta(META_TOTP_SECRET, secret_blob)
            self.db.set_meta(META_RECOVERY_CODES, encode_json(hashes))

        self._key = key
        self._entries = []
        return VaultCreation(
            totp_secret=secret,
            provisioning_uri=totp.provisioning_uri(secret),
            recovery_codes=recovery_codes,
        )

    # ------------------------------------------------------------ unlock
    def _stored_kdf_params(self) -> kdf.KdfParams:
        raw = self.db.get_meta(META_KDF)
        if raw is None:
            raise VaultCorruptionError("Vault is missing key-derivation settings.")
        try:
            return kdf.KdfParams.from_dict(decode_json(raw))
        except (ValueError, KeyError, json.JSONDecodeError) as exc:
            raise VaultCorruptionError("Vault key-derivation settings are invalid.") from exc

    def _derive_from_stored_salt(self, password: str) -> bytearray:
        salt = self.db.get_meta(META_SALT)
        if salt is None:
            raise VaultNotFoundError("No vault found.")
        return kdf.derive_key(password, salt, self._stored_kdf_params())

    def _decrypt_totp_secret(self, key: bytes | bytearray) -> str:
        blob = self.db.get_meta(META_TOTP_SECRET)
        if blob is None:
            raise VaultCorruptionError("Vault is missing its 2FA secret.")
        try:
            return crypto.decrypt_text(
                key, crypto.EncryptedBlob.from_bytes(blob), aad=TOTP_AAD
            )
        except crypto.CryptoError as exc:
            raise VaultCorruptionError("The 2FA secret could not be decrypted.") from exc

    def _recovery_hashes(self) -> list[str]:
        raw = self.db.get_meta(META_RECOVERY_CODES)
        if raw is None:
            return []
        try:
            data = decode_json(raw)
        except json.JSONDecodeError as exc:
            raise VaultCorruptionError("Recovery codes are stored incorrectly.") from exc
        return [str(item) for item in data]

    def unlock(
        self,
        master_password: str,
        otp_code: str = "",
        recovery_code: str | None = None,
    ) -> UnlockResult:
        """Verify the master password and a second factor, then load entries.

        Raises :class:`InvalidPasswordError`, :class:`InvalidTotpError` or
        :class:`InvalidRecoveryCodeError` without revealing which secret was
        checked beyond that.
        """
        if not self.db.has_vault():
            raise VaultNotFoundError("No vault found.")
        if self.is_unlocked:
            self.lock()

        key = self._derive_from_stored_salt(master_password)
        token = self.db.get_meta(META_VERIFY_TOKEN)
        if token is None or not crypto.verify_key(key, token):
            kdf.wipe(key)
            raise InvalidPasswordError("Incorrect master password.")

        used_recovery = False
        remaining = 0
        if recovery_code:
            hashes = self._recovery_hashes()
            index = totp.verify_recovery_code(recovery_code, hashes)
            if index is None:
                kdf.wipe(key)
                raise InvalidRecoveryCodeError("That recovery code is not valid.")
            remaining_hashes = hashes[:index] + hashes[index + 1 :]
            with self.db.transaction():
                self.db.set_meta(META_RECOVERY_CODES, encode_json(remaining_hashes))
            used_recovery = True
            remaining = len(remaining_hashes)
        else:
            try:
                secret = self._decrypt_totp_secret(key)
            except VaultCorruptionError:
                kdf.wipe(key)
                raise
            if not totp.verify_code(secret, otp_code):
                kdf.wipe(key)
                raise InvalidTotpError("Incorrect or expired 2FA code.")
            remaining = len(self._recovery_hashes())

        self._key = key
        try:
            self._entries = self._load_entries(key)
        except VaultCorruptionError:
            self.lock()
            raise
        return UnlockResult(
            used_recovery_code=used_recovery,
            remaining_recovery_codes=remaining,
        )

    def verify_master_password(self, password: str) -> bool:
        """Check a master password without unlocking or touching the session."""
        if not self.db.has_vault():
            raise VaultNotFoundError("No vault found.")
        key = self._derive_from_stored_salt(password)
        token = self.db.get_meta(META_VERIFY_TOKEN)
        valid = token is not None and crypto.verify_key(key, token)
        kdf.wipe(key)
        return valid

    def verify_totp(self, code: str) -> bool:
        """Check a code against the current vault (used during 2FA setup)."""
        key = self._require_unlocked()
        return totp.verify_code(self._decrypt_totp_secret(key), code)

    def get_totp_secret(self) -> str:
        """Return the TOTP secret while unlocked (for re-displaying setup info)."""
        return self._decrypt_totp_secret(self._require_unlocked())

    def get_provisioning_uri(self) -> str:
        return totp.provisioning_uri(self.get_totp_secret())

    def remaining_recovery_codes(self) -> int:
        return len(self._recovery_hashes())

    def regenerate_recovery_codes(self) -> list[str]:
        """Replace all recovery codes and return the new plaintext codes once."""
        self._require_unlocked()
        codes = totp.generate_recovery_codes()
        with self.db.transaction():
            self.db.set_meta(
                META_RECOVERY_CODES,
                encode_json([totp.hash_recovery_code(code) for code in codes]),
            )
        return codes

    # ------------------------------------------------------------- entries
    def _encrypt_payload(self, key: bytes | bytearray, payload: dict) -> crypto.EncryptedBlob:
        return crypto.encrypt_text(key, json.dumps(payload), aad=ENTRY_AAD)

    def _load_entries(self, key: bytes | bytearray) -> list[Entry]:
        entries: list[Entry] = []
        for row in self.db.list_entry_rows():
            blob = crypto.EncryptedBlob(bytes(row["nonce"]), bytes(row["ciphertext"]))
            try:
                payload = json.loads(
                    crypto.decrypt_text(key, blob, aad=ENTRY_AAD)
                )
            except (crypto.CryptoError, json.JSONDecodeError) as exc:
                raise VaultCorruptionError(
                    f"Entry {row['id']} could not be decrypted. "
                    "The database may have been tampered with."
                ) from exc
            entries.append(
                Entry.from_payload(
                    payload,
                    entry_id=row["id"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
            )
        return self._sorted(entries)

    @staticmethod
    def _sorted(entries: list[Entry]) -> list[Entry]:
        return sorted(
            entries,
            key=lambda e: (
                not e.favorite,
                e.site.casefold(),
                e.username.casefold(),
            ),
        )

    def entries(self) -> list[Entry]:
        """Decrypted entries, favourites first, then alphabetical by site."""
        self._require_unlocked()
        return list(self._entries)

    def get_entry(self, entry_id: int) -> Entry | None:
        self._require_unlocked()
        return next((e for e in self._entries if e.id == entry_id), None)

    def search(
        self,
        query: str = "",
        category: str | None = None,
        favorites_only: bool = False,
    ) -> list[Entry]:
        self._require_unlocked()
        results = [
            entry
            for entry in self._entries
            if entry.matches(query)
            and (not favorites_only or entry.favorite)
            and (not category or entry.category == category)
        ]
        return self._sorted(results)

    def categories(self) -> list[str]:
        self._require_unlocked()
        return sorted({entry.category for entry in self._entries}, key=str.casefold)

    def add_entry(
        self,
        site: str,
        username: str = "",
        password: str = "",
        notes: str = "",
        category: str = DEFAULT_CATEGORY,
        favorite: bool = False,
        url: str = "",
        totp_secret: str = "",
    ) -> Entry:
        key = self._require_unlocked()
        if not site.strip():
            raise ValueError("Site name is required.")

        entry = Entry(
            site=site.strip(),
            username=username,
            password=password,
            url=url,
            notes=notes,
            totp_secret=totp_secret,
            category=(category or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY,
            favorite=favorite,
        )
        blob = self._encrypt_payload(key, entry.to_payload())
        entry.id = self.db.insert_entry(blob.nonce, blob.ciphertext)
        row = self.db.get_entry_row(entry.id)
        if row is not None:
            entry.created_at = row["created_at"]
            entry.updated_at = row["updated_at"]

        self._entries.append(entry)
        self._entries = self._sorted(self._entries)
        return entry

    def update_entry(self, entry: Entry) -> Entry:
        key = self._require_unlocked()
        if entry.id is None:
            raise ValueError("Cannot update an entry without an id.")
        if not entry.site.strip():
            raise ValueError("Site name is required.")
        entry.site = entry.site.strip()
        entry.category = (entry.category or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY

        blob = self._encrypt_payload(key, entry.to_payload())
        self.db.update_entry(entry.id, blob.nonce, blob.ciphertext)
        row = self.db.get_entry_row(entry.id)
        if row is not None:
            entry.updated_at = row["updated_at"]

        self._entries = self._sorted(
            [entry if existing.id == entry.id else existing for existing in self._entries]
        )
        return entry

    def delete_entry(self, entry_id: int) -> None:
        self._require_unlocked()
        self.db.delete_entry(entry_id)
        self._entries = [entry for entry in self._entries if entry.id != entry_id]

    def toggle_favorite(self, entry_id: int) -> Entry | None:
        entry = self.get_entry(entry_id)
        if entry is None:
            return None
        entry.favorite = not entry.favorite
        return self.update_entry(entry)

    def count(self) -> int:
        return len(self._entries)

    # ------------------------------------------------------ master password
    def change_master_password(self, current_password: str, new_password: str) -> None:
        """Re-key the whole vault under a new master password."""
        self._require_unlocked()
        if len(new_password) < MIN_MASTER_PASSWORD_LENGTH:
            raise ValueError(
                f"New master password must be at least {MIN_MASTER_PASSWORD_LENGTH} characters."
            )

        old_key = self._derive_from_stored_salt(current_password)
        token = self.db.get_meta(META_VERIFY_TOKEN)
        if token is None or not crypto.verify_key(old_key, token):
            kdf.wipe(old_key)
            raise InvalidPasswordError("Current master password is incorrect.")
        kdf.wipe(old_key)

        params = self._stored_kdf_params()
        new_salt = kdf.generate_salt()
        new_key = kdf.derive_key(new_password, new_salt, params)
        new_token = crypto.make_verify_token(new_key)
        secret = self._decrypt_totp_secret(self._key or b"")
        secret_blob = crypto.encrypt_text(new_key, secret, aad=TOTP_AAD).to_bytes()

        # Re-encrypt every entry with a fresh nonce under the new key.
        re_encrypted: list[tuple[int, bytes, bytes]] = []
        for entry in self._entries:
            blob = self._encrypt_payload(new_key, entry.to_payload())
            if entry.id is not None:
                re_encrypted.append((entry.id, blob.nonce, blob.ciphertext))

        with self.db.transaction():
            self.db.set_meta(META_SALT, new_salt)
            self.db.set_meta(META_KDF, encode_json(params.to_dict()))
            self.db.set_meta(META_VERIFY_TOKEN, new_token)
            self.db.set_meta(META_TOTP_SECRET, secret_blob)
            for entry_id, nonce, ciphertext in re_encrypted:
                self.db.update_entry(entry_id, nonce, ciphertext)

        if self._key is not None:
            kdf.wipe(self._key)
        self._key = new_key
        self._entries = self._load_entries(new_key)

    # ---------------------------------------------------------- backup
    def export_backup(self, path: str | Path) -> Path:
        """Write an encrypted backup. Data is already ciphertext at rest."""
        self._require_unlocked()
        from app.services import backup

        return backup.export_backup(self.db, path)

    def import_backup(self, path: str | Path) -> int:
        """Replace this vault with a backup. Must be called while locked."""
        if self.is_unlocked:
            raise VaultError("Lock the vault before importing a backup.")
        from app.services import backup

        summary = backup.import_backup(self.db, path)
        self._entries = []
        self._key = None
        return summary["entries"]

    # ------------------------------------------------------------- lock
    def lock(self) -> None:
        """Zero the key and drop every decrypted entry."""
        if self._key is not None:
            kdf.wipe(self._key)
        self._key = None
        self._entries = []

    def close(self) -> None:
        self.lock()
        self.db.close()
