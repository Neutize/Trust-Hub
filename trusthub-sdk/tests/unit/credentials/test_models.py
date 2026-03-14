"""Tests for W3C Verifiable Credential models."""

from datetime import datetime, timedelta, timezone

import pytest

from trusthub.credentials.models import (
    CredentialProof,
    PresentationRequest,
    VerifiablePresentation,
    W3CVerifiableCredential,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class TestCredentialModels:
    def test_credential_proof_creation(self) -> None:
        proof = CredentialProof(
            created=_now(),
            verification_method="did:trusthub:acme:abc123#key-pqc-1",
            proof_value="deadbeef",
        )
        assert proof.type == "MLDSASignature2024"
        assert proof.proof_purpose == "assertionMethod"
        assert proof.proof_value == "deadbeef"

    def test_w3c_credential_creation(self) -> None:
        now = _now()
        vc = W3CVerifiableCredential(
            id="urn:uuid:12345",
            issuer="did:trusthub:acme:issuer1",
            issuance_date=now,
            credential_subject={"id": "did:trusthub:acme:subject1", "role": "admin"},
        )
        assert vc.id == "urn:uuid:12345"
        assert vc.issuer == "did:trusthub:acme:issuer1"
        assert "VerifiableCredential" in vc.type
        assert vc.credential_subject["id"] == "did:trusthub:acme:subject1"
        assert vc.status == "active"
        assert vc.proof is None
        assert vc.expiration_date is None
        assert "https://www.w3.org/2018/credentials/v1" in vc.context

    def test_w3c_credential_with_expiry(self) -> None:
        now = _now()
        exp = now + timedelta(hours=1)
        vc = W3CVerifiableCredential(
            id="urn:uuid:99999",
            issuer="did:trusthub:acme:issuer1",
            issuance_date=now,
            expiration_date=exp,
            credential_subject={"id": "did:trusthub:acme:subject1"},
        )
        assert vc.expiration_date == exp

    def test_presentation_request_creation(self) -> None:
        req = PresentationRequest(
            id="req-001",
            requested_types=["AgentCapability"],
            requested_issuer="did:trusthub:acme:issuer1",
            purpose="Verify agent capabilities",
        )
        assert req.id == "req-001"
        assert "AgentCapability" in req.requested_types
        assert req.requested_issuer == "did:trusthub:acme:issuer1"

    def test_verifiable_presentation_creation(self) -> None:
        now = _now()
        vc = W3CVerifiableCredential(
            id="urn:uuid:12345",
            issuer="did:trusthub:acme:issuer1",
            issuance_date=now,
            credential_subject={"id": "did:trusthub:acme:subject1"},
        )
        vp = VerifiablePresentation(
            id="urn:uuid:vp-001",
            holder="did:trusthub:acme:holder1",
            verifiable_credential=[vc],
        )
        assert vp.id == "urn:uuid:vp-001"
        assert "VerifiablePresentation" in vp.type
        assert len(vp.verifiable_credential) == 1
        assert vp.holder == "did:trusthub:acme:holder1"

    def test_credential_frozen(self) -> None:
        now = _now()
        vc = W3CVerifiableCredential(
            id="urn:uuid:frozen-test",
            issuer="did:trusthub:acme:issuer1",
            issuance_date=now,
            credential_subject={"id": "did:trusthub:acme:subject1"},
        )
        with pytest.raises(Exception):
            vc.status = "revoked"
