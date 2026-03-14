"""Tests for encrypted key storage."""

from datetime import datetime, timezone

import pytest

from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import (
    InvalidPassphraseError,
    KeyNotFoundError,
    KeyStoreLockedError,
)
from trusthub.keystore.models import KeyMetadata
from trusthub.keystore.store import KeyStore


@pytest.fixture
def store(tmp_path):
    ks = KeyStore(path=tmp_path / "test_keystore.db")
    ks.initialize("test-passphrase")
    return ks


class TestKeyStore:
    def test_initialize_and_unlock(self, tmp_path):
        ks = KeyStore(path=tmp_path / "ks.db")
        assert not ks.is_initialized
        ks.initialize("pass123")
        assert ks.is_initialized
        assert ks.is_unlocked

    def test_lock_and_unlock(self, store):
        assert store.is_unlocked
        store.lock()
        assert not store.is_unlocked
        store.unlock("test-passphrase")
        assert store.is_unlocked

    def test_wrong_passphrase(self, store):
        store.lock()
        with pytest.raises(InvalidPassphraseError):
            store.unlock("wrong-passphrase")

    def test_store_and_retrieve_keypair(self, store):
        signer = PQCSigner()
        kp = signer.generate_keypair()
        did = "did:trusthub:acme:test123456789012345678901234567890ab"
        meta = KeyMetadata(
            did=did,
            algorithm=kp.algorithm,
            security_level=3,
            fingerprint=kp.fingerprint,
            created_at=datetime.now(timezone.utc),
        )
        store.store_keypair(did, kp, meta)
        retrieved = store.get_keypair(did)
        assert retrieved.public_key == kp.public_key
        assert retrieved.secret_key == kp.secret_key
        assert retrieved.algorithm == kp.algorithm

    def test_get_nonexistent_raises(self, store):
        with pytest.raises(KeyNotFoundError):
            store.get_keypair("did:trusthub:acme:nonexistent1234567890123456789012")

    def test_locked_store_raises(self, store):
        store.lock()
        with pytest.raises(KeyStoreLockedError):
            store.get_keypair("did:trusthub:acme:test123456789012345678901234567890ab")

    def test_list_keys(self, store):
        signer = PQCSigner()
        for i in range(3):
            kp = signer.generate_keypair()
            did = f"did:trusthub:acme:test{i}23456789012345678901234567890ab"
            meta = KeyMetadata(
                did=did,
                algorithm=kp.algorithm,
                security_level=3,
                fingerprint=kp.fingerprint,
                created_at=datetime.now(timezone.utc),
            )
            store.store_keypair(did, kp, meta)
        keys = store.list_keys()
        assert len(keys) == 3

    def test_delete_key(self, store):
        signer = PQCSigner()
        kp = signer.generate_keypair()
        did = "did:trusthub:acme:test123456789012345678901234567890ab"
        meta = KeyMetadata(
            did=did,
            algorithm=kp.algorithm,
            security_level=3,
            fingerprint=kp.fingerprint,
            created_at=datetime.now(timezone.utc),
        )
        store.store_keypair(did, kp, meta)
        store.delete_key(did)
        with pytest.raises(KeyNotFoundError):
            store.get_keypair(did)

    def test_get_public_key(self, store):
        signer = PQCSigner()
        kp = signer.generate_keypair()
        did = "did:trusthub:acme:test123456789012345678901234567890ab"
        meta = KeyMetadata(
            did=did,
            algorithm=kp.algorithm,
            security_level=3,
            fingerprint=kp.fingerprint,
            created_at=datetime.now(timezone.utc),
        )
        store.store_keypair(did, kp, meta)
        pk = store.get_public_key(did)
        assert pk == kp.public_key
