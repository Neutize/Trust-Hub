"""Trust score computation from ledger entries."""

from __future__ import annotations

import json
import math
import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from trusthub.constants import LedgerEntryType
from trusthub.ledger.models import LedgerEntry, TrustScoreEntry
from trusthub.ledger.store import LedgerStore


class TrustScoringConfig(BaseModel):
    """Configuration for trust score computation."""

    weights: dict[str, float] = Field(default_factory=lambda: {
        "verification": 0.4,
        "credential": 0.3,
        "delegation": 0.2,
        "revocation_penalty": 0.1,
    })
    time_decay_enabled: bool = False
    decay_half_life_days: float = 30.0
    saturation_proofs: float = 5.0
    saturation_credentials: float = 3.0
    saturation_delegations: float = 3.0
    saturation_revocations: float = 3.0


class TrustScorer:
    """Computes trust scores from verifiable ledger entries.

    Score is a weighted sum of:
    - verification_count: number of trust proofs about this subject
    - credential_count: number of active credentials held
    - delegation_count: number of delegations received
    - revocation_penalty: negative weight for revocations against this subject

    When time decay is enabled, each entry's contribution is multiplied by
    an exponential decay factor based on its age:
        factor = 2^(-age_days / half_life_days)

    All normalized to 0.0–1.0 range.
    """

    DEFAULT_WEIGHTS = {
        "verification": 0.4,
        "credential": 0.3,
        "delegation": 0.2,
        "revocation_penalty": 0.1,
    }

    def __init__(
        self,
        store: LedgerStore,
        weights: dict[str, float] | None = None,
        config: TrustScoringConfig | None = None,
    ) -> None:
        self._store = store
        self._config = config or TrustScoringConfig()
        if weights is not None:
            self._config.weights = weights
        self._weights = self._config.weights

    def _decay_factor(self, entry: LedgerEntry, now: datetime) -> float:
        """Compute time-decay factor for a ledger entry.

        Returns 1.0 if decay is disabled, otherwise exponential decay.
        """
        if not self._config.time_decay_enabled:
            return 1.0
        age = now - entry.timestamp
        age_days = age.total_seconds() / 86400.0
        half_life = self._config.decay_half_life_days
        return math.pow(2.0, -age_days / half_life)

    def _decayed_count(self, entries: list[LedgerEntry], now: datetime) -> float:
        """Sum of decay factors for a list of entries (effective count)."""
        return sum(self._decay_factor(e, now) for e in entries)

    def compute_score(self, subject_did: str) -> TrustScoreEntry:
        """Compute a trust score for a subject based on their ledger history.

        Args:
            subject_did: The DID to compute a trust score for.

        Returns:
            A TrustScoreEntry with the computed score.
        """
        now = datetime.now(timezone.utc)

        proofs = self._store.query(
            subject_did=subject_did,
            entry_type=LedgerEntryType.TRUST_PROOF,
        )
        credentials = self._store.query(
            subject_did=subject_did,
            entry_type=LedgerEntryType.CREDENTIAL,
        )
        delegations = self._store.query(
            subject_did=subject_did,
            entry_type=LedgerEntryType.DELEGATION,
        )
        revocations = self._store.query(
            subject_did=subject_did,
            entry_type=LedgerEntryType.REVOCATION,
        )

        cfg = self._config

        # Compute component scores with optional time decay (saturating at 1.0)
        proof_count = self._decayed_count(proofs, now) if proofs else 0.0
        cred_count = self._decayed_count(credentials, now) if credentials else 0.0
        deleg_count = self._decayed_count(delegations, now) if delegations else 0.0
        revoc_count = self._decayed_count(revocations, now) if revocations else 0.0

        verification_score = min(proof_count / cfg.saturation_proofs, 1.0)
        credential_score = min(cred_count / cfg.saturation_credentials, 1.0)
        delegation_score = min(deleg_count / cfg.saturation_delegations, 1.0)
        revocation_penalty = min(revoc_count / cfg.saturation_revocations, 1.0)

        components = {
            "verification": round(verification_score, 4),
            "credential": round(credential_score, 4),
            "delegation": round(delegation_score, 4),
            "revocation_penalty": round(revocation_penalty, 4),
        }

        # Weighted sum
        w = self._weights
        raw = (
            w["verification"] * verification_score
            + w["credential"] * credential_score
            + w["delegation"] * delegation_score
            - w["revocation_penalty"] * revocation_penalty
        )

        # Clamp to [0, 1]
        score = max(0.0, min(1.0, raw))

        entry_ids = (
            [e.entry_id for e in proofs]
            + [e.entry_id for e in credentials]
            + [e.entry_id for e in delegations]
        )

        return TrustScoreEntry(
            score_id=str(uuid.uuid4()),
            subject_did=subject_did,
            score=round(score, 4),
            components=components,
            computed_from=entry_ids,
            computed_at=now,
        )

    def compute_cross_org_score(
        self, subject_did: str, org_trust_factor: float = 1.0
    ) -> TrustScoreEntry:
        """Compute a trust score scaled by a cross-org trust factor.

        Args:
            subject_did: The DID to score.
            org_trust_factor: Multiplier from federation trust level (0.0-1.0).

        Returns:
            A TrustScoreEntry with the cross-org adjusted score.
        """
        entry = self.compute_score(subject_did)
        adjusted = round(max(0.0, min(1.0, entry.score * org_trust_factor)), 4)
        return TrustScoreEntry(
            score_id=entry.score_id,
            subject_did=entry.subject_did,
            score=adjusted,
            components={**entry.components, "org_trust_factor": org_trust_factor},
            computed_from=entry.computed_from,
            computed_at=entry.computed_at,
        )

    def record_score(self, subject_did: str) -> TrustScoreEntry:
        """Compute and persist a trust score to the ledger.

        Args:
            subject_did: The DID to score.

        Returns:
            The persisted TrustScoreEntry.
        """
        score_entry = self.compute_score(subject_did)

        self._store.append(
            entry_type=LedgerEntryType.TRUST_SCORE,
            issuer_did="system",
            subject_did=subject_did,
            payload=score_entry.model_dump(mode="json"),
        )

        return score_entry

    def get_latest_score(self, subject_did: str) -> TrustScoreEntry | None:
        """Get the most recently recorded trust score for a subject."""
        entries = self._store.query(
            subject_did=subject_did,
            entry_type=LedgerEntryType.TRUST_SCORE,
        )
        if not entries:
            return None
        latest = entries[-1]
        payload = json.loads(latest.payload_json)
        return TrustScoreEntry(**payload)

    def get_score_history(
        self, subject_did: str, limit: int = 10
    ) -> list[TrustScoreEntry]:
        """Get the history of trust scores for a subject."""
        entries = self._store.query(
            subject_did=subject_did,
            entry_type=LedgerEntryType.TRUST_SCORE,
            limit=limit,
        )
        scores = []
        for entry in entries:
            payload = json.loads(entry.payload_json)
            scores.append(TrustScoreEntry(**payload))
        return scores
