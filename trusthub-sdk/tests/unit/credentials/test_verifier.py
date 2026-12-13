"""Tests for CredentialVerifier."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from trusthub.constants import LedgerEntryType, MLDSALevel
from trusthub.credentials.issuer import CredentialIssuer
from trusthub.credentials.verifier import CredentialVerifier
from trusthub.credentials.models import VerifiablePresentation, W3CVerifiableCredential
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import (
    CredentialExpiredError,
    CredentialRevokedError,
    DIDNotFoundError,
    InvalidSignatureError,
    VerificationError,
)
from trusthub.identity.resolver import DIDResolver
from trusthub.agent.trust_agent import TrustAgent
from trusthub.ledger.store import LedgerStore


@pytest.fixture()
def signer() -> PQCSigner:
    return PQCSigner(MLDSALevel.LEVEL_3)


@pytest.fixture()
def resolver() -> DIDResolver:
    return DIDResolver()


@pytest.fixture()
def agent(resolver: DIDResolver, tmp_path) -> TrustAgent:
    return TrustAgent.create(
        org="acme",
        entity_type="agent",
        resolver=resolver,
        audit_path=tmp_path / "audit.db",
    )


@pytest.fixture()
def issuer_and_vc(agent, signer, resolver, tmp_path):
    """Create an issuer and a valid credential using the agent's keypair."""
    keypair = signer.generate_keypair()
    # We need to issue with the agent's own keypair so verification works
    # The agent's signing keypair is private, so we use a separate signer
    # but we need the DID doc's public key to match the signing key.
    # Instead, let's create the issuer using the agent's internal keypair.
    # Access the agent's internal keypair for issuing
    agent_keypair = agent._signing_keypair
    agent_signer = agent._signer

    credential_issuer = CredentialIssuer(
        signer=agent_signer,
        keypair=agent_keypair,
    )
    vc = credential_issuer.issue(
        issuer_did=agent.did,
        subject_did="did:trusthub:acme:subject1",
        credential_types=["AgentCapability"],
        claims={"role": "admin"},
    )
    return credential_issuer, vc


class TestCredentialVerifier:
    def test_verify_valid_credential(
        self, resolver, signer, issuer_and_vc
    ) -> None:
        _, vc = issuer_and_vc
        verifier = CredentialVerifier(resolver=resolver, signer=signer)
        assert verifier.verify(vc) is True

    def test_verify_expired_credential_raises(
        self, resolver, agent, tmp_path
    ) -> None:
        agent_signer = agent._signer
        agent_keypair = agent._signing_keypair

        credential_issuer = CredentialIssuer(
            signer=agent_signer,
            keypair=agent_keypair,
        )
        # Issue with a TTL that has already passed
        vc = credential_issuer.issue(
            issuer_did=agent.did,
            subject_did="did:trusthub:acme:subject1",
            credential_types=["AgentCapability"],
            claims={},
            ttl_seconds=0,  # expires immediately
        )
        # Force expiration into the past
        expired_vc = vc.model_copy(
            update={
                "expiration_date": datetime.now(timezone.utc) - timedelta(hours=1)
            }
        )

        verifier = CredentialVerifier(resolver=resolver, signer=agent_signer)
        with pytest.raises(CredentialExpiredError):
            verifier.verify(expired_vc)

    def test_verify_no_proof_returns_false(self, resolver, signer) -> None:
        now = datetime.now(timezone.utc)
        vc = W3CVerifiableCredential(
            id="urn:uuid:no-proof",
            issuer="did:trusthub:acme:issuer1",
            issuance_date=now,
            credential_subject={"id": "did:trusthub:acme:subject1"},
            proof=None,
        )
        verifier = CredentialVerifier(resolver=resolver, signer=signer)
        assert verifier.verify(vc) is False

    def test_verify_invalid_signature_raises(
        self, resolver, signer, issuer_and_vc
    ) -> None:
        _, vc = issuer_and_vc
        # Tamper with the proof value
        tampered_proof = vc.proof.model_copy(
            update={"proof_value": "00" * len(vc.proof.proof_value)}
        )
        tampered_vc = vc.model_copy(update={"proof": tampered_proof})

        verifier = CredentialVerifier(resolver=resolver, signer=signer)
        with pytest.raises((InvalidSignatureError, VerificationError)):
            verifier.verify(tampered_vc)

    def test_verify_unresolvable_issuer_raises(self, signer) -> None:
        empty_resolver = DIDResolver()
        now = datetime.now(timezone.utc)
        from trusthub.credentials.models import CredentialProof

        vc = W3CVerifiableCredential(
            id="urn:uuid:unresolvable",
            issuer="did:trusthub:unknown:nobody",
            issuance_date=now,
            credential_subject={"id": "did:trusthub:acme:subject1"},
            proof=CredentialProof(
                created=now,
                verification_method="did:trusthub:unknown:nobody#key-pqc-1",
                proof_value="deadbeef",
            ),
        )
        verifier = CredentialVerifier(resolver=empty_resolver, signer=signer)
        with pytest.raises(DIDNotFoundError):
            verifier.verify(vc)

    def test_verify_presentation_all_valid(
        self, resolver, signer, agent
    ) -> None:
        vc = agent.credential_issuer().issue(agent.did, agent.did, ["AgentCapability"], {})
        verifier = CredentialVerifier(resolver=resolver, signer=signer)
        result = verifier.verify_presentation(agent.present([vc]))
        assert result["valid"] is True
        assert len(result["results"]) == 1
        assert result["results"][0]["valid"] is True

    def test_copied_credentials_are_refused(self, resolver, signer, agent, tmp_path) -> None:
        thief = TrustAgent.create(
            org="acme", entity_type="agent", resolver=resolver, audit_path=tmp_path / "thief.db"
        )
        verifier = CredentialVerifier(resolver=resolver, signer=signer)
        vc = agent.credential_issuer().issue(agent.did, agent.did, ["AgentCapability"], {})
        real, forged = agent.present([vc]), thief.present([vc])

        assert verifier.verify_presentation(real)["valid"]
        for attack in (
            forged,
            forged.model_copy(update={"holder": agent.did}),
            real.model_copy(update={"proof": None}),
            real.model_copy(update={"verifiable_credential": []}),
            agent.present([]),
        ):
            assert not verifier.verify_presentation(attack)["valid"]

    def test_deactivated_identities_are_refused(self, resolver, signer, agent) -> None:
        verifier = CredentialVerifier(resolver=resolver, signer=signer)
        vc = agent.credential_issuer().issue(agent.did, agent.did, ["AgentCapability"], {})
        shown = agent.present([vc])
        document = resolver.resolve(agent.did)
        resolver.register(document.model_copy(update={"deactivated": True}))
        assert not verifier.verify_presentation(shown)["valid"]
        with pytest.raises(VerificationError, match="deactivated"):
            verifier.verify(vc)

    def test_holder_and_issuer_may_use_different_security_levels(
        self, resolver, signer, agent, tmp_path
    ) -> None:
        holder = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver,
                                   security_level=5, audit_path=tmp_path / "holder.db")
        vc = agent.credential_issuer().issue(agent.did, holder.did, ["AgentCapability"], {})
        result = CredentialVerifier(resolver=resolver, signer=signer).verify_presentation(
            holder.present([vc]))
        assert result["valid"], result

    def test_verify_presentation_with_invalid(
        self, resolver, signer, issuer_and_vc
    ) -> None:
        _, valid_vc = issuer_and_vc
        now = datetime.now(timezone.utc)
        invalid_vc = W3CVerifiableCredential(
            id="urn:uuid:invalid",
            issuer="did:trusthub:acme:issuer1",
            issuance_date=now,
            credential_subject={"id": "did:trusthub:acme:subject1"},
            proof=None,
        )
        vp = VerifiablePresentation(
            id="urn:uuid:vp-mixed",
            holder="did:trusthub:acme:holder1",
            verifiable_credential=[valid_vc, invalid_vc],
        )
        verifier = CredentialVerifier(resolver=resolver, signer=signer)
        result = verifier.verify_presentation(vp)
        assert result["valid"] is False

    def test_verify_revoked_credential(
        self, resolver, agent, signer, tmp_path
    ) -> None:
        ledger = LedgerStore(path=tmp_path / "ledger.db")
        agent_signer = agent._signer
        agent_keypair = agent._signing_keypair

        credential_issuer = CredentialIssuer(
            signer=agent_signer,
            keypair=agent_keypair,
            ledger_store=ledger,
        )
        vc = credential_issuer.issue(
            issuer_did=agent.did,
            subject_did="did:trusthub:acme:subject1",
            credential_types=["AgentCapability"],
            claims={"role": "admin"},
        )

        # Record a revocation in the ledger
        ledger.append(
            entry_type=LedgerEntryType.REVOCATION,
            issuer_did=agent.did,
            subject_did=vc.id,
            payload={"reason": "compromised"},
            signature="",
        )

        verifier = CredentialVerifier(
            resolver=resolver, signer=signer, ledger_store=ledger
        )
        with pytest.raises(CredentialRevokedError):
            verifier.verify(vc)
