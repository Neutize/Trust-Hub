"""Performance integration tests — verify operations stay within bounds."""

import time

import pytest

from trusthub.constants import LedgerEntryType, MLDSALevel
from trusthub.crypto.signing import PQCSigner
from trusthub.ledger.integrity import build_merkle_root, verify_ledger_chain
from trusthub.ledger.store import LedgerStore


class TestPerformance:
    def test_ledger_100_appends_under_2s(self, tmp_path):
        store = LedgerStore(tmp_path / "perf_ledger.db")
        start = time.perf_counter()
        for i in range(100):
            store.append(
                LedgerEntryType.TRUST_PROOF,
                "did:trusthub:acme:issuer123456789012345678901234",
                "did:trusthub:acme:subject12345678901234567890123",
                {"n": i},
            )
        elapsed = time.perf_counter() - start
        assert elapsed < 2.0, f"100 appends took {elapsed:.2f}s (expected < 2s)"

    def test_merkle_root_100_entries_under_1s(self, tmp_path):
        store = LedgerStore(tmp_path / "merkle_perf.db")
        for i in range(100):
            store.append(
                LedgerEntryType.TRUST_PROOF,
                "did:trusthub:acme:issuer123456789012345678901234",
                "did:trusthub:acme:subject12345678901234567890123",
                {"n": i},
            )
        start = time.perf_counter()
        root = build_merkle_root(tmp_path / "merkle_perf.db")
        elapsed = time.perf_counter() - start
        assert root is not None
        assert elapsed < 1.0, f"Merkle root took {elapsed:.2f}s"

    def test_chain_verify_100_entries_under_1s(self, tmp_path):
        store = LedgerStore(tmp_path / "chain_perf.db")
        for i in range(100):
            store.append(
                LedgerEntryType.TRUST_PROOF,
                "did:trusthub:acme:issuer123456789012345678901234",
                "did:trusthub:acme:subject12345678901234567890123",
                {"n": i},
            )
        start = time.perf_counter()
        valid, count = verify_ledger_chain(tmp_path / "chain_perf.db")
        elapsed = time.perf_counter() - start
        assert valid is True
        assert count == 100
        assert elapsed < 1.0, f"Chain verify took {elapsed:.2f}s"

    def test_keygen_under_500ms(self):
        signer = PQCSigner(MLDSALevel.LEVEL_3)
        start = time.perf_counter()
        signer.generate_keypair()
        elapsed = time.perf_counter() - start
        assert elapsed < 0.5, f"Keygen took {elapsed:.2f}s"

    def test_sign_verify_under_100ms(self):
        signer = PQCSigner(MLDSALevel.LEVEL_3)
        keypair = signer.generate_keypair()
        message = b"Performance test message"

        start = time.perf_counter()
        sig = signer.sign(message, keypair.secret_key)
        signer.verify(message, sig, keypair.public_key)
        elapsed = time.perf_counter() - start
        assert elapsed < 0.1, f"Sign+verify took {elapsed:.2f}s"
