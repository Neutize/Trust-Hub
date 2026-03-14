"""Advanced trust scoring tests — configurable weights, time decay, cross-org."""

import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import LedgerEntryType
from trusthub.identity.resolver import DIDResolver
from trusthub.ledger.scoring import TrustScorer, TrustScoringConfig
from trusthub.ledger.store import LedgerStore


@pytest.fixture
def setup(tmp_path):
    resolver = DIDResolver()
    admin = TrustAgent.create(
        org="acme", entity_type="human", resolver=resolver,
        audit_path=tmp_path / "audit.db",
    )
    worker = TrustAgent.create(
        org="acme", entity_type="agent", resolver=resolver,
        audit_path=tmp_path / "audit.db",
    )
    store = LedgerStore(tmp_path / "ledger.db")
    return admin, worker, store


class TestAdvancedScoring:
    def test_custom_weights(self, setup):
        admin, worker, store = setup
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 2})

        # Heavy verification weight
        scorer = TrustScorer(store, weights={
            "verification": 0.8,
            "credential": 0.1,
            "delegation": 0.05,
            "revocation_penalty": 0.05,
        })
        score = scorer.compute_score(worker.did)
        assert score.score > 0.3  # 2/5 proofs * 0.8 = 0.32

    def test_zero_weight_for_revocation(self, setup):
        admin, worker, store = setup
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        store.append(LedgerEntryType.REVOCATION, admin.did, worker.did, {"reason": "test"})

        scorer_normal = TrustScorer(store)
        scorer_no_penalty = TrustScorer(store, weights={
            "verification": 0.4,
            "credential": 0.3,
            "delegation": 0.2,
            "revocation_penalty": 0.0,
        })

        score_normal = scorer_normal.compute_score(worker.did).score
        score_no_penalty = scorer_no_penalty.compute_score(worker.did).score
        assert score_no_penalty >= score_normal

    def test_score_with_all_entry_types(self, setup):
        admin, worker, store = setup
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 2})
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 3})
        store.append(LedgerEntryType.CREDENTIAL, admin.did, worker.did, {"type": "cap"})
        store.append(LedgerEntryType.DELEGATION, admin.did, worker.did, {"cap": "tool:*"})

        scorer = TrustScorer(store)
        score = scorer.compute_score(worker.did)
        assert score.components["verification"] > 0
        assert score.components["credential"] > 0
        assert score.components["delegation"] > 0
        assert score.score > 0.4

    def test_score_saturates_at_one(self, setup):
        admin, worker, store = setup
        # Add many entries to saturate
        for i in range(20):
            store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": i})
        for i in range(10):
            store.append(LedgerEntryType.CREDENTIAL, admin.did, worker.did, {"n": i})
        for i in range(10):
            store.append(LedgerEntryType.DELEGATION, admin.did, worker.did, {"n": i})

        scorer = TrustScorer(store)
        score = scorer.compute_score(worker.did)
        assert score.score <= 1.0
        assert score.components["verification"] == 1.0
        assert score.components["credential"] == 1.0
        assert score.components["delegation"] == 1.0

    def test_score_floor_at_zero(self, setup):
        admin, worker, store = setup
        # Only revocations, no positive entries
        for i in range(10):
            store.append(LedgerEntryType.REVOCATION, admin.did, worker.did, {"n": i})

        scorer = TrustScorer(store)
        score = scorer.compute_score(worker.did)
        assert score.score == 0.0

    def test_score_history_ordering(self, setup):
        admin, worker, store = setup
        scorer = TrustScorer(store)

        # Record multiple scores
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        s1 = scorer.record_score(worker.did)

        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 2})
        s2 = scorer.record_score(worker.did)

        history = scorer.get_score_history(worker.did)
        assert len(history) == 2
        # Second score should be >= first (more proofs)
        assert history[1].score >= history[0].score

    def test_latest_score_is_most_recent(self, setup):
        admin, worker, store = setup
        scorer = TrustScorer(store)

        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        scorer.record_score(worker.did)

        store.append(LedgerEntryType.CREDENTIAL, admin.did, worker.did, {"n": 1})
        scorer.record_score(worker.did)

        latest = scorer.get_latest_score(worker.did)
        assert latest is not None
        assert latest.components["credential"] > 0

    def test_score_components_sum(self, setup):
        admin, worker, store = setup
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        store.append(LedgerEntryType.CREDENTIAL, admin.did, worker.did, {"n": 1})

        scorer = TrustScorer(store)
        score = scorer.compute_score(worker.did)

        # Verify all components are present
        assert "verification" in score.components
        assert "credential" in score.components
        assert "delegation" in score.components
        assert "revocation_penalty" in score.components


def _backdate_entries(db_path, days_ago: float):
    """Backdate all ledger entries to simulate old entries."""
    old_time = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
    conn = sqlite3.connect(str(db_path))
    conn.execute("UPDATE ledger_entries SET timestamp = ?", (old_time,))
    conn.commit()
    conn.close()


class TestTimeDecayScoring:
    def test_decay_disabled_by_default(self, setup):
        admin, worker, store = setup
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})

        scorer = TrustScorer(store)
        score = scorer.compute_score(worker.did)
        assert score.score > 0

    def test_decay_enabled_recent_entries_full_value(self, setup):
        admin, worker, store = setup
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})

        config = TrustScoringConfig(time_decay_enabled=True, decay_half_life_days=30)
        scorer = TrustScorer(store, config=config)
        score_decay = scorer.compute_score(worker.did)

        scorer_no_decay = TrustScorer(store)
        score_no_decay = scorer_no_decay.compute_score(worker.did)

        # Recent entries should have nearly identical scores
        assert abs(score_decay.score - score_no_decay.score) < 0.01

    def test_decay_reduces_old_entries(self, tmp_path):
        resolver = DIDResolver()
        admin = TrustAgent.create(org="acme", entity_type="human", resolver=resolver,
                                   audit_path=tmp_path / "audit.db")
        worker = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver,
                                    audit_path=tmp_path / "audit.db")

        db_path = tmp_path / "ledger.db"
        store = LedgerStore(db_path)
        for i in range(5):
            store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": i})

        # Score without decay
        scorer_no_decay = TrustScorer(store)
        score_before = scorer_no_decay.compute_score(worker.did).score

        # Backdate entries to 90 days ago (3 half-lives with 30-day half-life)
        _backdate_entries(db_path, 90)

        # Score with decay — old entries should count much less
        # Need to re-read from DB since entries are now old
        store2 = LedgerStore(db_path)
        config = TrustScoringConfig(time_decay_enabled=True, decay_half_life_days=30)
        scorer_decay = TrustScorer(store2, config=config)
        score_after = scorer_decay.compute_score(worker.did).score

        assert score_after < score_before

    def test_decay_half_life_effect(self, tmp_path):
        resolver = DIDResolver()
        admin = TrustAgent.create(org="acme", entity_type="human", resolver=resolver,
                                   audit_path=tmp_path / "audit.db")
        worker = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver,
                                    audit_path=tmp_path / "audit.db")

        db_path = tmp_path / "ledger.db"
        store = LedgerStore(db_path)
        for i in range(5):
            store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": i})

        # Backdate to exactly 1 half-life
        _backdate_entries(db_path, 30)

        store2 = LedgerStore(db_path)
        config = TrustScoringConfig(time_decay_enabled=True, decay_half_life_days=30)
        scorer = TrustScorer(store2, config=config)
        score = scorer.compute_score(worker.did)

        # At 1 half-life, each entry contributes ~0.5, so effective count ~ 2.5
        # verification_score = min(2.5 / 5, 1.0) = 0.5
        assert 0.15 < score.score < 0.25  # 0.5 * 0.4 weight = 0.20

    def test_short_half_life_aggressive_decay(self, tmp_path):
        resolver = DIDResolver()
        admin = TrustAgent.create(org="acme", entity_type="human", resolver=resolver,
                                   audit_path=tmp_path / "audit.db")
        worker = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver,
                                    audit_path=tmp_path / "audit.db")

        db_path = tmp_path / "ledger.db"
        store = LedgerStore(db_path)
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})

        _backdate_entries(db_path, 7)  # 1 week old

        store2 = LedgerStore(db_path)
        # 1-day half-life: after 7 days, factor = 2^(-7) ≈ 0.0078
        config_short = TrustScoringConfig(time_decay_enabled=True, decay_half_life_days=1)
        scorer_short = TrustScorer(store2, config=config_short)
        score_short = scorer_short.compute_score(worker.did).score

        # 365-day half-life: after 7 days, factor ≈ 0.987
        config_long = TrustScoringConfig(time_decay_enabled=True, decay_half_life_days=365)
        scorer_long = TrustScorer(store2, config=config_long)
        score_long = scorer_long.compute_score(worker.did).score

        assert score_short < score_long

    def test_scoring_config_model(self):
        config = TrustScoringConfig(
            time_decay_enabled=True,
            decay_half_life_days=14,
            saturation_proofs=10,
        )
        assert config.time_decay_enabled is True
        assert config.decay_half_life_days == 14
        assert config.saturation_proofs == 10
        assert config.saturation_credentials == 3.0  # default

    def test_config_custom_saturation(self, setup):
        admin, worker, store = setup
        # With default saturation of 5, 5 proofs = 1.0
        for i in range(5):
            store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": i})

        config = TrustScoringConfig(saturation_proofs=10)
        scorer = TrustScorer(store, config=config)
        score = scorer.compute_score(worker.did)
        # 5/10 = 0.5 verification score (not saturated)
        assert score.components["verification"] == 0.5


class TestCrossOrgScoring:
    def test_cross_org_score_full_trust(self, setup):
        admin, worker, store = setup
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})

        scorer = TrustScorer(store)
        score = scorer.compute_cross_org_score(worker.did, org_trust_factor=1.0)
        base = scorer.compute_score(worker.did)
        assert score.score == base.score

    def test_cross_org_score_reduced_trust(self, setup):
        admin, worker, store = setup
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})

        scorer = TrustScorer(store)
        base = scorer.compute_score(worker.did)
        reduced = scorer.compute_cross_org_score(worker.did, org_trust_factor=0.5)
        assert reduced.score < base.score
        assert reduced.components["org_trust_factor"] == 0.5

    def test_cross_org_score_zero_trust(self, setup):
        admin, worker, store = setup
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})

        scorer = TrustScorer(store)
        score = scorer.compute_cross_org_score(worker.did, org_trust_factor=0.0)
        assert score.score == 0.0
