"""Tests for ledger integrity verification."""

import sqlite3

import pytest

from trusthub.constants import LedgerEntryType
from trusthub.exceptions import LedgerIntegrityError, InvalidMerkleProofError
from trusthub.ledger.integrity import (
    build_merkle_root,
    generate_inclusion_proof,
    verify_inclusion_proof,
    verify_ledger_chain,
)
from trusthub.ledger.merkle import MerkleTree
from trusthub.ledger.store import LedgerStore


class TestVerifyLedgerChain:
    def test_empty_chain(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        valid, count = verify_ledger_chain(tmp_path / "ledger.db")
        assert valid is True
        assert count == 0

    def test_valid_chain(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"n": 1})
        store.append(LedgerEntryType.CREDENTIAL, "a", "c", {"n": 2})
        store.append(LedgerEntryType.DELEGATION, "a", "b", {"n": 3})
        valid, count = verify_ledger_chain(tmp_path / "ledger.db")
        assert valid is True
        assert count == 3

    def test_tampered_entry_detected(self, tmp_path):
        db_path = tmp_path / "ledger.db"
        store = LedgerStore(db_path)
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"n": 1})
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"n": 2})

        # Tamper with the entry hash
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "UPDATE ledger_entries SET entry_hash = 'tampered' WHERE sequence = 1"
        )
        conn.commit()
        conn.close()

        with pytest.raises(LedgerIntegrityError):
            verify_ledger_chain(db_path)

    def test_broken_chain_link_detected(self, tmp_path):
        db_path = tmp_path / "ledger.db"
        store = LedgerStore(db_path)
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"n": 1})
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"n": 2})

        # Break the chain link
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "UPDATE ledger_entries SET previous_hash = 'broken' WHERE sequence = 2"
        )
        conn.commit()
        conn.close()

        with pytest.raises(LedgerIntegrityError):
            verify_ledger_chain(db_path)


class TestMerkleRoot:
    def test_empty_ledger(self, tmp_path):
        LedgerStore(tmp_path / "ledger.db")
        root = build_merkle_root(tmp_path / "ledger.db")
        assert root == ""

    def test_merkle_root_from_entries(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"n": 1})
        store.append(LedgerEntryType.CREDENTIAL, "a", "c", {"n": 2})
        root = build_merkle_root(tmp_path / "ledger.db")
        assert len(root) == 64

    def test_merkle_root_deterministic(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"n": 1})
        r1 = build_merkle_root(tmp_path / "ledger.db")
        r2 = build_merkle_root(tmp_path / "ledger.db")
        assert r1 == r2


class TestInclusionProof:
    def test_generate_and_verify(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        e1 = store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {"n": 1})
        e2 = store.append(LedgerEntryType.CREDENTIAL, "a", "c", {"n": 2})
        e3 = store.append(LedgerEntryType.DELEGATION, "a", "b", {"n": 3})

        proof = generate_inclusion_proof(tmp_path / "ledger.db", e2.entry_id)
        assert proof.leaf_hash == e2.entry_hash
        assert verify_inclusion_proof(proof) is True

    def test_entry_not_found(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.TRUST_PROOF, "a", "b", {})
        with pytest.raises(LedgerIntegrityError):
            generate_inclusion_proof(tmp_path / "ledger.db", "nonexistent")

    def test_invalid_proof_raises(self):
        from trusthub.ledger.models import MerkleProof
        bad_proof = MerkleProof(
            leaf_hash="aa" * 32,
            proof_hashes=["bb" * 32],
            directions=["right"],
            root_hash="cc" * 32,
            leaf_index=0,
            tree_size=2,
        )
        with pytest.raises(InvalidMerkleProofError):
            verify_inclusion_proof(bad_proof)
