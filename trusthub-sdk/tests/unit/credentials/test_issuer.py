"""Tests for CredentialIssuer."""

from __future__ import annotations

import pytest

from trusthub.constants import CREDENTIAL_CONTEXT_TRUSTHUB, LedgerEntryType, MLDSALevel
from trusthub.credentials.issuer import CredentialIssuer
from trusthub.credentials.models import W3CVerifiableCredential
from trusthub.crypto.signing import PQCSigner
from trusthub.ledger.store import LedgerStore

ISSUER_DID = "did:trusthub:acme:issuer1"
SUBJECT_DID = "did:trusthub:acme:subject1"


@pytest.fixture()
def signer() -> PQCSigner:
    return PQCSigner(MLDSALevel.LEVEL_3)


@pytest.fixture()
def keypair(signer: PQCSigner):
    return signer.generate_keypair()


@pytest.fixture()
def issuer(signer, keypair) -> CredentialIssuer:
    return CredentialIssuer(signer=signer, keypair=keypair)


class TestCredentialIssuer:
    def test_issue_credential(self, issuer: CredentialIssuer) -> None:
        vc = issuer.issue(
            issuer_did=ISSUER_DID,
            subject_did=SUBJECT_DID,
            credential_types=["AgentCapability"],
            claims={"role": "admin"},
        )
        assert isinstance(vc, W3CVerifiableCredential)
        assert vc.issuer == ISSUER_DID
        assert vc.credential_subject["id"] == SUBJECT_DID

    def test_issue_with_claims(self, issuer: CredentialIssuer) -> None:
        vc = issuer.issue(
            issuer_did=ISSUER_DID,
            subject_did=SUBJECT_DID,
            credential_types=["AgentCapability"],
            claims={"role": "admin", "level": 5},
        )
        assert vc.credential_subject["role"] == "admin"
        assert vc.credential_subject["level"] == 5

    def test_issue_with_expiry(self, issuer: CredentialIssuer) -> None:
        vc = issuer.issue(
            issuer_did=ISSUER_DID,
            subject_did=SUBJECT_DID,
            credential_types=["AgentCapability"],
            claims={},
            ttl_seconds=3600,
        )
        assert vc.expiration_date is not None

    def test_issue_with_ledger_recording(
        self, signer: PQCSigner, keypair, tmp_path
    ) -> None:
        ledger = LedgerStore(path=tmp_path / "ledger.db")
        issuer = CredentialIssuer(signer=signer, keypair=keypair, ledger_store=ledger)
        issuer.issue(
            issuer_did=ISSUER_DID,
            subject_did=SUBJECT_DID,
            credential_types=["AgentCapability"],
            claims={"role": "admin"},
        )
        entries = ledger.query(entry_type=LedgerEntryType.CREDENTIAL)
        assert len(entries) == 1
        assert entries[0].issuer_did == ISSUER_DID

    def test_batch_issue(self, issuer: CredentialIssuer) -> None:
        subjects = [
            {
                "subject_did": "did:trusthub:acme:s1",
                "credential_types": ["AgentCapability"],
                "claims": {"role": "reader"},
            },
            {
                "subject_did": "did:trusthub:acme:s2",
                "credential_types": ["AgentCapability"],
                "claims": {"role": "writer"},
            },
        ]
        results = issuer.batch_issue(issuer_did=ISSUER_DID, subjects=subjects)
        assert len(results) == 2
        assert results[0].credential_subject["id"] == "did:trusthub:acme:s1"
        assert results[1].credential_subject["id"] == "did:trusthub:acme:s2"

    def test_issue_returns_proof(self, issuer: CredentialIssuer) -> None:
        vc = issuer.issue(
            issuer_did=ISSUER_DID,
            subject_did=SUBJECT_DID,
            credential_types=["AgentCapability"],
            claims={},
        )
        assert vc.proof is not None

    def test_issue_proof_has_signature(self, issuer: CredentialIssuer) -> None:
        vc = issuer.issue(
            issuer_did=ISSUER_DID,
            subject_did=SUBJECT_DID,
            credential_types=["AgentCapability"],
            claims={},
        )
        assert vc.proof is not None
        assert len(vc.proof.proof_value) > 0
        # Verify it's valid hex
        bytes.fromhex(vc.proof.proof_value)

    def test_issue_sets_context(self, issuer: CredentialIssuer) -> None:
        vc = issuer.issue(
            issuer_did=ISSUER_DID,
            subject_did=SUBJECT_DID,
            credential_types=["AgentCapability"],
            claims={},
        )
        assert "https://www.w3.org/2018/credentials/v1" in vc.context
        assert CREDENTIAL_CONTEXT_TRUSTHUB in vc.context
