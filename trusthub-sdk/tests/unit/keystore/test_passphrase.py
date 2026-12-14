"""A copied keystore file must be slow to guess, and older files are upgraded."""

from __future__ import annotations

import sqlite3

import pytest

from trusthub.crypto.kdf import PASSPHRASE_ROUNDS, derive_old_master_key
from trusthub.crypto.signing import PQCSigner
from trusthub.crypto.symmetric import AESGCMCipher
from trusthub.exceptions import InvalidPassphraseError
from trusthub.keystore.models import KeyMetadata
from trusthub.keystore.store import _CHECK_VALUE, KeyStore

DID = "did:trusthub:acme:a1"


def meta(path):
    with sqlite3.connect(path) as conn:
        return dict(conn.execute("SELECT key, value FROM keystore_meta").fetchall())


def test_guessing_is_slow(tmp_path):
    KeyStore(tmp_path / "k.db").initialize("pass")
    assert int(meta(tmp_path / "k.db")["rounds"]) == PASSPHRASE_ROUNDS >= 600_000


def test_an_older_keystore_opens_and_is_upgraded(tmp_path):
    path = tmp_path / "k.db"
    store = KeyStore(path)
    pair = PQCSigner().generate_keypair()
    salt = b"s" * 32
    store._cipher = old = AESGCMCipher(derive_old_master_key("pass", salt))
    store.store_keypair(DID, pair, KeyMetadata.model_construct(
        did=DID, security_level=3, status="active", algorithm=pair.algorithm))
    with sqlite3.connect(path) as conn:
        conn.executemany("INSERT INTO keystore_meta VALUES (?, ?)",
                         [("salt", salt), ("check", old.encrypt(_CHECK_VALUE))])

    with pytest.raises(InvalidPassphraseError):
        KeyStore(path).unlock("wrong")
    assert "rounds" not in meta(path)

    for _ in range(2):  # the upgrade, and then the new way
        opened = KeyStore(path)
        opened.unlock("pass")
        assert opened.get_keypair(DID).secret_key == pair.secret_key
    assert meta(path)["salt"] != salt
    with sqlite3.connect(path) as conn, pytest.raises(Exception):  # noqa: B017
        old.decrypt(conn.execute("SELECT encrypted_secret_key FROM keys").fetchone()[0])
