"""Tests for trust scoring."""

from trusthub.constants import LedgerEntryType
from trusthub.ledger.scoring import TrustScorer
from trusthub.ledger.store import LedgerStore


class TestTrustScorer:
    def test_empty_history_zero_score(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        scorer = TrustScorer(store)
        entry = scorer.compute_score("did:nobody")
        assert entry.score == 0.0

    def test_score_with_proofs(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        for i in range(3):
            store.append(LedgerEntryType.TRUST_PROOF, "did:v", "did:s", {"n": i})
        scorer = TrustScorer(store)
        entry = scorer.compute_score("did:s")
        assert entry.score > 0.0
        assert entry.components["verification"] > 0.0

    def test_score_with_credentials(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.CREDENTIAL, "did:i", "did:s", {"type": "cap"})
        scorer = TrustScorer(store)
        entry = scorer.compute_score("did:s")
        assert entry.components["credential"] > 0.0

    def test_score_with_delegations(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.DELEGATION, "did:a", "did:s", {"caps": ["*"]})
        scorer = TrustScorer(store)
        entry = scorer.compute_score("did:s")
        assert entry.components["delegation"] > 0.0

    def test_revocations_reduce_score(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        for i in range(3):
            store.append(LedgerEntryType.TRUST_PROOF, "did:v", "did:s", {"n": i})
        scorer = TrustScorer(store)
        score_before = scorer.compute_score("did:s").score

        store.append(LedgerEntryType.REVOCATION, "did:v", "did:s", {"reason": "bad"})
        score_after = scorer.compute_score("did:s").score
        assert score_after < score_before

    def test_score_normalized_range(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        for i in range(20):
            store.append(LedgerEntryType.TRUST_PROOF, "did:v", "did:s", {"n": i})
            store.append(LedgerEntryType.CREDENTIAL, "did:i", "did:s", {"n": i})
        scorer = TrustScorer(store)
        entry = scorer.compute_score("did:s")
        assert 0.0 <= entry.score <= 1.0

    def test_record_score_persists(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.TRUST_PROOF, "did:v", "did:s", {"n": 1})
        scorer = TrustScorer(store)
        scorer.record_score("did:s")
        latest = scorer.get_latest_score("did:s")
        assert latest is not None
        assert latest.score > 0.0

    def test_score_history(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        scorer = TrustScorer(store)
        scorer.record_score("did:s")
        store.append(LedgerEntryType.TRUST_PROOF, "did:v", "did:s", {})
        scorer.record_score("did:s")
        history = scorer.get_score_history("did:s")
        assert len(history) == 2

    def test_custom_weights(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        store.append(LedgerEntryType.TRUST_PROOF, "did:v", "did:s", {})
        weights = {"verification": 1.0, "credential": 0.0, "delegation": 0.0, "revocation_penalty": 0.0}
        scorer = TrustScorer(store, weights=weights)
        entry = scorer.compute_score("did:s")
        assert entry.score > 0.0

    def test_no_latest_score(self, tmp_path):
        store = LedgerStore(tmp_path / "ledger.db")
        scorer = TrustScorer(store)
        assert scorer.get_latest_score("did:nobody") is None
