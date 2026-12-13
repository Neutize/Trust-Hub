"""Integration tests for W3C Verifiable Credential exchange."""

import time

import pytest

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import MLDSALevel
from trusthub.credentials.holder import CredentialHolder
from trusthub.credentials.issuer import CredentialIssuer
from trusthub.credentials.verifier import CredentialVerifier
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import CredentialExpiredError, InvalidSignatureError
from trusthub.identity.resolver import DIDResolver
from trusthub.ledger.store import LedgerStore


@pytest.fixture
def setup(tmp_path):
    resolver = DIDResolver()
    signer = PQCSigner(MLDSALevel.LEVEL_3)

    issuer_agent = TrustAgent.create(
        org="acme", entity_type="human", resolver=resolver,
        audit_path=tmp_path / "audit.db",
    )
    holder_agent = TrustAgent.create(
        org="acme", entity_type="agent", resolver=resolver,
        audit_path=tmp_path / "audit.db",
    )
    # Use the issuer's own keypair so verifier can match DID document's public key
    keypair = issuer_agent._signing_keypair
    store = LedgerStore(tmp_path / "ledger.db")

    ci = CredentialIssuer(signer=signer, keypair=keypair, ledger_store=store)
    cv = CredentialVerifier(resolver=resolver, signer=signer, ledger_store=store)
    holder = CredentialHolder(holder_did=holder_agent.did)

    return ci, cv, holder, issuer_agent, holder_agent, signer, keypair, store


class TestCredentialExchange:
    def test_full_issue_hold_present_verify(self, setup):
        ci, cv, holder, issuer, holder_agent, signer, keypair, _ = setup

        # Issue
        cred = ci.issue(
            issuer.did, holder_agent.did,
            ["VerifiableCredential", "SecurityClearance"],
            {"level": "top-secret"},
        )

        # Hold
        holder.store(cred)
        assert len(holder.list_credentials()) == 1

        # Present
        pres = holder.create_presentation(
            [cred.id], signer=signer, keypair=holder_agent._signing_keypair,
        )
        assert len(pres.verifiable_credential) == 1

        # Verify
        result = cv.verify_presentation(pres)
        assert result["valid"] is True

    def test_multiple_credentials_in_presentation(self, setup):
        ci, cv, holder, issuer, holder_agent, signer, keypair, _ = setup

        cred1 = ci.issue(issuer.did, holder_agent.did,
                         ["VerifiableCredential", "AgentCapability"],
                         {"cap": "search"})
        cred2 = ci.issue(issuer.did, holder_agent.did,
                         ["VerifiableCredential", "SecurityClearance"],
                         {"level": "high"})

        holder.store(cred1)
        holder.store(cred2)

        pres = holder.create_presentation(
            [cred1.id, cred2.id], signer=signer, keypair=holder_agent._signing_keypair,
        )
        assert len(pres.verifiable_credential) == 2

        result = cv.verify_presentation(pres)
        assert result["valid"] is True
        assert len(result["results"]) == 2

    def test_credential_with_ledger_recording(self, setup):
        ci, cv, holder, issuer, holder_agent, _, _, store = setup

        cred = ci.issue(issuer.did, holder_agent.did,
                         ["VerifiableCredential"], {})

        # Should be recorded in ledger
        entries = store.query(subject_did=holder_agent.did)
        assert len(entries) >= 1

    def test_expired_credential_rejected(self, setup):
        ci, cv, holder, issuer, holder_agent, _, _, _ = setup

        cred = ci.issue(
            issuer.did, holder_agent.did,
            ["VerifiableCredential"],
            {"test": True},
            ttl_seconds=1,
        )

        time.sleep(1.1)

        with pytest.raises(CredentialExpiredError):
            cv.verify(cred)

    def test_tampered_credential_rejected(self, setup):
        ci, cv, holder, issuer, holder_agent, _, _, _ = setup

        cred = ci.issue(issuer.did, holder_agent.did,
                         ["VerifiableCredential"], {"data": "original"})

        # Tamper
        tampered = cred.model_copy(update={
            "credential_subject": {"id": holder_agent.did, "data": "tampered"},
        })

        with pytest.raises(InvalidSignatureError):
            cv.verify(tampered)

    def test_cross_org_credential(self, setup, tmp_path):
        ci, cv, _, issuer, _, signer, keypair, _ = setup

        resolver_b = DIDResolver()
        agent_b = TrustAgent.create(
            org="globex", entity_type="agent", resolver=resolver_b,
            audit_path=tmp_path / "audit_b.db",
        )

        cred = ci.issue(
            issuer.did, agent_b.did,
            ["VerifiableCredential", "CrossOrgAccess"],
            {"access": "read"},
        )

        assert cred.credential_subject["id"] == agent_b.did
        assert cred.proof is not None

    def test_holder_filter_by_type(self, setup):
        ci, _, holder, issuer, holder_agent, _, _, _ = setup

        cred1 = ci.issue(issuer.did, holder_agent.did,
                         ["VerifiableCredential", "TypeA"], {})
        cred2 = ci.issue(issuer.did, holder_agent.did,
                         ["VerifiableCredential", "TypeB"], {})

        holder.store(cred1)
        holder.store(cred2)

        type_a = holder.list_credentials("TypeA")
        assert len(type_a) == 1

    def test_batch_issue_and_verify(self, setup):
        ci, cv, _, issuer, holder_agent, _, _, _ = setup

        subjects = [
            {"subject_did": holder_agent.did, "credential_types": ["VerifiableCredential", "Cap1"], "claims": {"n": 1}},
            {"subject_did": holder_agent.did, "credential_types": ["VerifiableCredential", "Cap2"], "claims": {"n": 2}},
        ]
        creds = ci.batch_issue(issuer.did, subjects)
        assert len(creds) == 2

        for cred in creds:
            assert cv.verify(cred) is True
