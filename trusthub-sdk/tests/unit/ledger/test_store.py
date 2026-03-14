"""Tests for ledger store."""

import pytest
from datetime import datetime, timezone, timedelta

from trusthub.constants import GENESIS_HASH, LedgerEntryType
from trusthub.exceptions import LedgerEntryNotFoundError
from trusthub.ledger.store import LedgerStore


class TestLedgerStoreBasic:
    def test_empty_store(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        assert store.count() == 0
        assert store.get_latest_hash() == GENESIS_HASH

    def test_append_entry(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        entry = store.append(
            entry_type=LedgerEntryType.TRUST_PROOF,
            issuer_did="did:trusthub:acme:issuer",
            subject_did="did:trusthub:acme:subject",
            payload={"proof_type": "identity_verified"},
        )
        assert entry.entry_id
        assert entry.entry_type == LedgerEntryType.TRUST_PROOF
        assert entry.sequence == 1
        assert entry.previous_hash == GENESIS_HASH

    def test_append_updates_hash_chain(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        e1 = store.append(
            entry_type=LedgerEntryType.TRUST_PROOF,
            issuer_did="a", subject_did="b", payload={"n": 1},
        )
        e2 = store.append(
            entry_type=LedgerEntryType.CREDENTIAL,
            issuer_did="a", subject_did="c", payload={"n": 2},
        )
        assert e2.previous_hash == e1.entry_hash
        assert e2.sequence == 2

    def test_get_entry(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        original = store.append(
            entry_type=LedgerEntryType.DELEGATION,
            issuer_did="a", subject_did="b", payload={"cap": "tool:search"},
        )
        retrieved = store.get(original.entry_id)
        assert retrieved.entry_id == original.entry_id
        assert retrieved.entry_hash == original.entry_hash

    def test_get_nonexistent_raises(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        with pytest.raises(LedgerEntryNotFoundError):
            store.get("nonexistent")


class TestLedgerStoreQuery:
    def _populate(self, store):
        store.append(LedgerEntryType.TRUST_PROOF, "did:a", "did:b", {"n": 1})
        store.append(LedgerEntryType.CREDENTIAL, "did:a", "did:c", {"n": 2})
        store.append(LedgerEntryType.TRUST_PROOF, "did:b", "did:a", {"n": 3})
        store.append(LedgerEntryType.DELEGATION, "did:a", "did:b", {"n": 4})
        store.append(LedgerEntryType.REVOCATION, "did:a", "did:c", {"n": 5})

    def test_query_all(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        self._populate(store)
        entries = store.query()
        assert len(entries) == 5

    def test_query_by_issuer(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        self._populate(store)
        entries = store.query(issuer_did="did:a")
        assert len(entries) == 4

    def test_query_by_subject(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        self._populate(store)
        entries = store.query(subject_did="did:b")
        assert len(entries) == 2

    def test_query_by_type(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        self._populate(store)
        entries = store.query(entry_type=LedgerEntryType.TRUST_PROOF)
        assert len(entries) == 2

    def test_query_with_limit(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        self._populate(store)
        entries = store.query(limit=3)
        assert len(entries) == 3
        assert entries[0].sequence == 1

    def test_query_preserves_order(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        self._populate(store)
        entries = store.query()
        for i in range(1, len(entries)):
            assert entries[i].sequence > entries[i - 1].sequence


class TestLedgerStoreCount:
    def test_count_all(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {})
        store.append(LedgerEntryType.CREDENTIAL, "a", "b", {})
        assert store.count() == 2

    def test_count_by_type(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {})
        store.append(LedgerEntryType.TRUST_PROOF, "a", "c", {})
        store.append(LedgerEntryType.CREDENTIAL, "a", "b", {})
        assert store.count(LedgerEntryType.TRUST_PROOF) == 2
        assert store.count(LedgerEntryType.CREDENTIAL) == 1


class TestLedgerStoreHashes:
    def test_get_all_hashes(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        e1 = store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"n": 1})
        e2 = store.append(LedgerEntryType.CREDENTIAL, "a", "c", {"n": 2})
        hashes = store.get_all_hashes()
        assert len(hashes) == 2
        assert hashes[0] == e1.entry_hash
        assert hashes[1] == e2.entry_hash

    def test_latest_hash_updates(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        assert store.get_latest_hash() == GENESIS_HASH
        e1 = store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {})
        assert store.get_latest_hash() == e1.entry_hash

    def test_payload_hash_deterministic(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        e1 = store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"key": "value"})
        e2 = store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"key": "value"})
        assert e1.payload_hash == e2.payload_hash

    def test_different_payloads_different_hashes(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        e1 = store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"key": "v1"})
        e2 = store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"key": "v2"})
        assert e1.payload_hash != e2.payload_hash
