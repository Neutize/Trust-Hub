"""Tests for TrustAgent."""

import json

import pytest

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import EntityType
from trusthub.identity.resolver import DIDResolver


@pytest.fixture
def shared_resolver():
    return DIDResolver()


@pytest.fixture
def agent(tmp_path, shared_resolver):
    return TrustAgent.create(
        org="acme",
        entity_type="agent",
        security_level=3,
        capabilities=["tool:test"],
        audit_path=tmp_path / "audit.db",
        resolver=shared_resolver,
    )


class TestTrustAgent:
    def test_create_agent(self, agent):
        assert agent.did.startswith("did:trusthub:acme:")
        assert agent.security_level == 3
        assert agent.public_key is not None
        assert agent.kem_public_key is not None

    def test_did_document(self, agent):
        doc = agent.did_document
        assert doc.id == agent.did
        assert doc.trust_hub.entity_type == EntityType.AGENT
        assert doc.trust_hub.security_level == 3

    def test_sign_message(self, agent):
        signed = agent.sign_message(b"hello world")
        assert signed.message == b"hello world"
        assert signed.algorithm.startswith("ML-DSA")
        assert len(signed.signature) > 0

    def test_sign_and_verify(self, tmp_path, shared_resolver):
        alice = TrustAgent.create(
            org="acme",
            audit_path=tmp_path / "alice_audit.db",
            resolver=shared_resolver,
        )
        bob = TrustAgent.create(
            org="acme",
            audit_path=tmp_path / "bob_audit.db",
            resolver=shared_resolver,
        )
        msg = alice.sign_message(b"hello bob")
        assert bob.verify_message(msg, alice.did) is True

    def test_verify_tampered_message_fails(self, tmp_path, shared_resolver):
        alice = TrustAgent.create(
            org="acme",
            audit_path=tmp_path / "alice_audit.db",
            resolver=shared_resolver,
        )
        bob = TrustAgent.create(
            org="acme",
            audit_path=tmp_path / "bob_audit.db",
            resolver=shared_resolver,
        )
        msg = alice.sign_message(b"original")
        # Tamper with message
        from trusthub.crypto.keys import SignedMessage
        tampered = SignedMessage(
            message=b"tampered",
            signature=msg.signature,
            algorithm=msg.algorithm,
            signer_fingerprint=msg.signer_fingerprint,
            timestamp=msg.timestamp,
        )
        from trusthub.exceptions import InvalidSignatureError, VerificationError
        with pytest.raises((InvalidSignatureError, VerificationError)):
            bob.verify_message(tampered, alice.did)

    def test_export_did_document(self, agent):
        exported = agent.export_did_document()
        assert isinstance(exported, dict)
        assert exported["id"] == agent.did
        assert "@context" in exported
        json_str = json.dumps(exported)
        assert len(json_str) > 100

    def test_different_entity_types(self, tmp_path, shared_resolver):
        for et in ["human", "agent", "organization", "orchestrator"]:
            a = TrustAgent.create(
                org="test",
                entity_type=et,
                audit_path=tmp_path / f"audit_{et}.db",
                resolver=shared_resolver,
            )
            assert a.did_document.trust_hub.entity_type == EntityType(et)

    def test_different_security_levels(self, tmp_path, shared_resolver):
        for level in [2, 3, 5]:
            a = TrustAgent.create(
                org="test",
                security_level=level,
                audit_path=tmp_path / f"audit_l{level}.db",
                resolver=shared_resolver,
            )
            assert a.security_level == level
