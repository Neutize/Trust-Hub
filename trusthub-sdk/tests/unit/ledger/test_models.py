"""Tests for ledger data models."""

from datetime import datetime, timezone

from trusthub.constants import (
    CredentialStatus,
    LedgerEntryType,
    RevocationType,
    TrustProofType,
)
from trusthub.ledger.models import (
    DelegationRecord,
    LedgerEntry,
    MerkleProof,
    RevocationRecord,
    TrustProof,
    TrustScoreEntry,
    VerifiableCredential,
)


class TestLedgerEntry:
    def test_create_entry(self):
        entry = LedgerEntry(
            entry_id="e1",
            entry_type=LedgerEntryType.TRUST_PROOF,
            timestamp=datetime.now(timezone.utc),
            issuer_did="did:trusthub:acme:abc",
            subject_did="did:trusthub:acme:def",
            payload_json="{}",
            payload_hash="aaa",
            previous_hash="bbb",
            entry_hash="ccc",
            signature="ddd",
            sequence=1,
        )
        assert entry.entry_type == LedgerEntryType.TRUST_PROOF
        assert entry.sequence == 1

    def test_entry_is_frozen(self):
        entry = LedgerEntry(
            entry_id="e1",
            entry_type=LedgerEntryType.CREDENTIAL,
            timestamp=datetime.now(timezone.utc),
            issuer_did="a",
            subject_did="b",
            payload_json="{}",
            payload_hash="x",
            previous_hash="y",
            entry_hash="z",
            signature="s",
            sequence=1,
        )
        try:
            entry.sequence = 2
            assert False, "Should be frozen"
        except Exception:
            pass


class TestTrustProof:
    def test_create_proof(self):
        proof = TrustProof(
            verifier_did="did:trusthub:acme:v1",
            subject_did="did:trusthub:acme:s1",
            proof_type=TrustProofType.IDENTITY_VERIFIED,
        )
        assert proof.confidence == 1.0
        assert proof.evidence_hash is None

    def test_proof_with_evidence(self):
        proof = TrustProof(
            verifier_did="v",
            subject_did="s",
            proof_type=TrustProofType.HANDSHAKE_COMPLETED,
            evidence_hash="abc123",
            confidence=0.95,
        )
        assert proof.evidence_hash == "abc123"
        assert proof.confidence == 0.95


class TestVerifiableCredential:
    def test_create_credential(self):
        cred = VerifiableCredential(
            credential_id="c1",
            issuer_did="did:trusthub:acme:issuer",
            subject_did="did:trusthub:acme:subject",
            credential_type="AgentCapability",
            claims={"capability": "tool:search"},
            issuance_date=datetime.now(timezone.utc),
        )
        assert cred.status == CredentialStatus.ACTIVE
        assert cred.expiration_date is None

    def test_credential_with_expiry(self):
        now = datetime.now(timezone.utc)
        cred = VerifiableCredential(
            credential_id="c2",
            issuer_did="i",
            subject_did="s",
            credential_type="Access",
            issuance_date=now,
            expiration_date=now,
            status=CredentialStatus.REVOKED,
        )
        assert cred.status == CredentialStatus.REVOKED


class TestDelegationRecord:
    def test_create_delegation(self):
        d = DelegationRecord(
            delegation_id="d1",
            delegator_did="did:trusthub:acme:admin",
            delegate_did="did:trusthub:acme:worker",
            capabilities=["tool:search", "tool:calculator"],
            created_at=datetime.now(timezone.utc),
        )
        assert len(d.capabilities) == 2
        assert d.chain_depth == 0
        assert d.expires_at is None


class TestRevocationRecord:
    def test_create_revocation(self):
        r = RevocationRecord(
            revocation_id="r1",
            revoker_did="did:trusthub:acme:admin",
            target_entry_id="c1",
            reason="compromised",
            revocation_type=RevocationType.CREDENTIAL,
            revoked_at=datetime.now(timezone.utc),
        )
        assert r.revocation_type == RevocationType.CREDENTIAL


class TestTrustScoreEntry:
    def test_create_score(self):
        s = TrustScoreEntry(
            score_id="s1",
            subject_did="did:trusthub:acme:agent1",
            score=0.85,
            components={"verification": 0.9, "credential": 0.8},
            computed_from=["e1", "e2"],
            computed_at=datetime.now(timezone.utc),
        )
        assert s.score == 0.85
        assert len(s.components) == 2


class TestMerkleProof:
    def test_create_proof(self):
        p = MerkleProof(
            leaf_hash="aaa",
            proof_hashes=["bbb", "ccc"],
            directions=["left", "right"],
            root_hash="ddd",
            leaf_index=0,
            tree_size=4,
        )
        assert p.tree_size == 4
        assert len(p.proof_hashes) == 2
