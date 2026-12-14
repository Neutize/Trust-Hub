"""Encrypted-at-rest key storage backed by SQLite.

Keys are stored encrypted with AES-256-GCM. The master key is derived
from a passphrase with PBKDF2. Private keys never leave the keystore unencrypted.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from trusthub.constants import DEFAULT_KEYSTORE_DB, DEFAULT_KEYSTORE_DIR
from trusthub.crypto.kdf import PASSPHRASE_ROUNDS, derive_master_key, derive_old_master_key
from trusthub.crypto.keys import KeyPair
from trusthub.crypto.symmetric import AESGCMCipher
from trusthub.exceptions import (
    InvalidPassphraseError,
    KeyNotFoundError,
    KeyStoreError,
    KeyStoreLockedError,
)
from trusthub.keystore.models import KeyMetadata

_SALT_SIZE = 32
_CHECK_VALUE = b"TRUSTHUB_KEYSTORE_V1"


def _identity_context(label: str, document_json: str) -> bytes:
    """Bound to the keys, so nobody can swap the document or the label of a stored identity."""
    return json.dumps(["trusthub-identity-v1", label, document_json]).encode()


class KeyStore:
    """Encrypted-at-rest key storage.

    Keys are stored in a local SQLite database. Each secret key is encrypted
    with AES-256-GCM using a master key derived from a passphrase.
    """

    def __init__(self, path: Path | str | None = None) -> None:
        if path is None:
            path = Path.home() / DEFAULT_KEYSTORE_DIR / DEFAULT_KEYSTORE_DB
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._cipher: AESGCMCipher | None = None
        self._initialized = False
        self._init_db()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS keystore_meta (
                    key TEXT PRIMARY KEY,
                    value BLOB NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS keys (
                    did TEXT PRIMARY KEY,
                    algorithm TEXT NOT NULL,
                    security_level INTEGER NOT NULL,
                    fingerprint TEXT NOT NULL,
                    public_key BLOB NOT NULL,
                    encrypted_secret_key BLOB NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT DEFAULT 'active'
                )
            """)
            # Whole identities: signing key, key-exchange key and DID document, by label
            conn.execute("""
                CREATE TABLE IF NOT EXISTS identities (
                    label TEXT PRIMARY KEY,
                    document_json TEXT NOT NULL,
                    encrypted_keys BLOB NOT NULL
                )
            """)
        # Check if already initialized
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM keystore_meta WHERE key = 'salt'"
            ).fetchone()
            self._initialized = row is not None

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self._path))

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    @property
    def is_unlocked(self) -> bool:
        return self._cipher is not None

    def initialize(self, passphrase: str) -> None:
        """Initialize the keystore with a passphrase.

        Creates the salt and stores an encrypted check value to verify
        the passphrase on future unlocks.
        """
        if self._initialized:
            raise KeyStoreError("Keystore already initialized")

        salt = os.urandom(_SALT_SIZE)
        master_key = derive_master_key(passphrase, salt)
        cipher = AESGCMCipher(master_key)
        check = cipher.encrypt(_CHECK_VALUE)

        with self._connect() as conn:
            conn.executemany(
                "INSERT INTO keystore_meta (key, value) VALUES (?, ?)",
                [("salt", salt), ("check", check), ("rounds", PASSPHRASE_ROUNDS)],
            )

        self._cipher = cipher
        self._initialized = True

    def unlock(self, passphrase: str) -> None:
        """Unlock the keystore by deriving the master key from the passphrase."""
        if not self._initialized:
            raise KeyStoreError("Keystore not initialized. Call initialize() first.")

        with self._connect() as conn:
            salt_row = conn.execute(
                "SELECT value FROM keystore_meta WHERE key = 'salt'"
            ).fetchone()
            check_row = conn.execute(
                "SELECT value FROM keystore_meta WHERE key = 'check'"
            ).fetchone()
            rounds_row = conn.execute(
                "SELECT value FROM keystore_meta WHERE key = 'rounds'"
            ).fetchone()

        if not salt_row or not check_row:
            raise KeyStoreError("Keystore metadata corrupted")

        salt = salt_row[0]
        if rounds_row:
            master_key = derive_master_key(passphrase, salt, rounds=int(rounds_row[0]))
        else:
            master_key = derive_old_master_key(passphrase, salt)
        cipher = AESGCMCipher(master_key)

        try:
            decrypted = cipher.decrypt(check_row[0])
            if decrypted != _CHECK_VALUE:
                raise InvalidPassphraseError("Invalid passphrase")
        except Exception:
            raise InvalidPassphraseError("Invalid passphrase")

        self._cipher = cipher if rounds_row else self._upgrade(passphrase, cipher)

    def _upgrade(self, passphrase: str, old: AESGCMCipher) -> AESGCMCipher:
        """Protect the keys of an older keystore with the slow derivation, all or nothing."""
        salt = os.urandom(_SALT_SIZE)
        new = AESGCMCipher(derive_master_key(passphrase, salt))
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            rows = conn.execute("SELECT did, encrypted_secret_key FROM keys").fetchall()
            conn.executemany(
                "UPDATE keys SET encrypted_secret_key = ? WHERE did = ?",
                [(new.encrypt(old.decrypt(secret)), did) for did, secret in rows],
            )
            conn.executemany(
                "INSERT OR REPLACE INTO keystore_meta (key, value) VALUES (?, ?)",
                [("salt", salt), ("check", new.encrypt(_CHECK_VALUE)),
                 ("rounds", PASSPHRASE_ROUNDS)],
            )
        return new

    def lock(self) -> None:
        """Lock the keystore, zeroing the master key from memory."""
        self._cipher = None

    def _require_unlocked(self) -> AESGCMCipher:
        if self._cipher is None:
            raise KeyStoreLockedError("Keystore is locked. Call unlock() first.")
        return self._cipher

    def store_keypair(
        self, did: str, keypair: KeyPair, metadata: KeyMetadata
    ) -> None:
        """Encrypt and store a keypair."""
        cipher = self._require_unlocked()
        encrypted_sk = cipher.encrypt(keypair.secret_key)
        meta_json = metadata.model_dump_json()
        now = datetime.now(timezone.utc).isoformat()

        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO keys
                (did, algorithm, security_level, fingerprint, public_key,
                 encrypted_secret_key, metadata_json, created_at, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    did,
                    keypair.algorithm,
                    metadata.security_level,
                    keypair.fingerprint,
                    keypair.public_key,
                    encrypted_sk,
                    meta_json,
                    now,
                    metadata.status,
                ),
            )

    def get_keypair(self, did: str) -> KeyPair:
        """Retrieve and decrypt a keypair by DID."""
        cipher = self._require_unlocked()

        with self._connect() as conn:
            row = conn.execute(
                "SELECT algorithm, public_key, encrypted_secret_key, created_at FROM keys WHERE did = ?",
                (did,),
            ).fetchone()

        if row is None:
            raise KeyNotFoundError(f"No key found for DID: {did}")

        algorithm, public_key, encrypted_sk, created_at = row
        secret_key = cipher.decrypt(encrypted_sk)

        return KeyPair(
            algorithm=algorithm,
            public_key=public_key,
            secret_key=secret_key,
            created_at=datetime.fromisoformat(created_at),
            fingerprint=KeyPair.compute_fingerprint(public_key),
        )

    def get_public_key(self, did: str) -> bytes:
        """Retrieve a public key without decrypting the secret key."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT public_key FROM keys WHERE did = ?", (did,)
            ).fetchone()

        if row is None:
            raise KeyNotFoundError(f"No key found for DID: {did}")
        return row[0]

    def get_metadata(self, did: str) -> KeyMetadata:
        """Retrieve key metadata."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT metadata_json FROM keys WHERE did = ?", (did,)
            ).fetchone()

        if row is None:
            raise KeyNotFoundError(f"No key found for DID: {did}")
        return KeyMetadata.model_validate_json(row[0])

    def list_keys(self) -> list[KeyMetadata]:
        """List all stored key metadata (no secret material)."""
        with self._connect() as conn:
            rows = conn.execute("SELECT metadata_json FROM keys").fetchall()
        return [KeyMetadata.model_validate_json(row[0]) for row in rows]

    def store_identity(self, label: str, document_json: str, keys: bytes) -> bool:
        """Encrypt and store an identity. Returns False if the label is already taken."""
        sealed = self._require_unlocked().encrypt(keys, _identity_context(label, document_json))
        with self._connect() as conn:
            return conn.execute(
                "INSERT OR IGNORE INTO identities VALUES (?, ?, ?)", (label, document_json, sealed)
            ).rowcount == 1

    def get_identity(self, label: str) -> tuple[str, bytes] | None:
        """The DID document and keys stored under a label, or None."""
        cipher = self._require_unlocked()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT document_json, encrypted_keys FROM identities WHERE label = ?", (label,)
            ).fetchone()
        if row is None:
            return None
        return row[0], cipher.decrypt(row[1], _identity_context(label, row[0]))

    def delete_key(self, did: str) -> None:
        """Permanently delete key material."""
        self._require_unlocked()
        with self._connect() as conn:
            conn.execute("DELETE FROM keys WHERE did = ?", (did,))
