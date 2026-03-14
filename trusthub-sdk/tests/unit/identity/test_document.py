"""Tests for TrustHubDIDDocument."""

import json

from trusthub.constants import EntityType, MLDSALevel, MLKEMLevel
from trusthub.crypto.kem import PQCKeyExchange
from trusthub.crypto.signing import PQCSigner
from trusthub.identity.did import TrustHubDID
from trusthub.identity.document import build_did_document


class TestDIDDocument:
    def _make_doc(self, org="acme", entity_type=EntityType.AGENT):
        signer = PQCSigner(MLDSALevel.LEVEL_3)
        kem = PQCKeyExchange(MLKEMLevel.LEVEL_3)
        sig_kp = signer.generate_keypair()
        kem_kp = kem.generate_keypair()
        did = TrustHubDID.create(org, sig_kp.public_key)
        doc = build_did_document(
            did_string=str(did),
            controller=str(did),
            pqc_public_key_multibase=sig_kp.public_key_multibase(),
            kem_public_key_multibase=kem_kp.public_key_multibase(),
            entity_type=entity_type,
            security_level=3,
            hybrid_mode=False,
        )
        return doc, did, sig_kp, kem_kp

    def test_build_document(self):
        doc, did, _, _ = self._make_doc()
        assert doc.id == str(did)
        assert doc.controller == str(did)
        assert len(doc.verification_method) == 2  # PQC + KEM (no hybrid)
        assert doc.trust_hub.entity_type == EntityType.AGENT
        assert doc.trust_hub.security_level == 3

    def test_document_has_authentication(self):
        doc, _, _, _ = self._make_doc()
        assert len(doc.authentication) >= 1
        assert doc.authentication[0].endswith("#key-pqc-1")

    def test_document_has_key_agreement(self):
        doc, _, _, _ = self._make_doc()
        assert len(doc.key_agreement) >= 1
        assert doc.key_agreement[0].endswith("#key-kem-1")

    def test_document_serialization_roundtrip(self):
        doc, _, _, _ = self._make_doc()
        json_str = doc.model_dump_json(by_alias=True)
        parsed = json.loads(json_str)
        assert parsed["id"] == doc.id
        assert parsed["trustHub"]["entityType"] == "agent"
        assert parsed["@context"][0] == "https://www.w3.org/ns/did/v1"

    def test_document_with_hybrid_mode(self):
        signer = PQCSigner()
        kem = PQCKeyExchange()
        from trusthub.crypto.hybrid import HybridSigner
        hybrid = HybridSigner()
        hybrid_kp = hybrid.generate_keypair()
        kem_kp = kem.generate_keypair()
        did = TrustHubDID.create("acme", hybrid_kp.pqc_keypair.public_key)
        doc = build_did_document(
            did_string=str(did),
            controller=str(did),
            pqc_public_key_multibase=hybrid_kp.pqc_keypair.public_key_multibase(),
            kem_public_key_multibase=kem_kp.public_key_multibase(),
            ecc_public_key_multibase=hybrid_kp.ecc_keypair.public_key_multibase(),
            entity_type=EntityType.AGENT,
            security_level=3,
            hybrid_mode=True,
        )
        assert len(doc.verification_method) == 3  # PQC + KEM + ECC
        assert doc.trust_hub.hybrid_mode is True

    def test_document_with_capabilities(self):
        doc, _, _, _ = self._make_doc()
        doc2 = build_did_document(
            did_string=doc.id,
            controller=doc.id,
            pqc_public_key_multibase="ztest",
            kem_public_key_multibase="ztest",
            entity_type=EntityType.AGENT,
            security_level=3,
            hybrid_mode=False,
            capabilities=["tool:payment_api", "scope:read"],
        )
        assert doc2.trust_hub.capabilities == ["tool:payment_api", "scope:read"]

    def test_canonical_bytes_excludes_proof(self):
        doc, _, _, _ = self._make_doc()
        canonical = doc.canonical_bytes()
        parsed = json.loads(canonical)
        assert "proof" not in parsed

    def test_content_hash_deterministic(self):
        doc, _, _, _ = self._make_doc()
        h1 = doc.content_hash()
        h2 = doc.content_hash()
        assert h1 == h2
        assert len(h1) == 64  # SHA3-256 hex

    def test_entity_types(self):
        for entity_type in EntityType:
            doc, _, _, _ = self._make_doc(entity_type=entity_type)
            assert doc.trust_hub.entity_type == entity_type

    def test_document_with_service_endpoint(self):
        signer = PQCSigner()
        kem = PQCKeyExchange()
        sig_kp = signer.generate_keypair()
        kem_kp = kem.generate_keypair()
        did = TrustHubDID.create("acme", sig_kp.public_key)
        doc = build_did_document(
            did_string=str(did),
            controller=str(did),
            pqc_public_key_multibase=sig_kp.public_key_multibase(),
            kem_public_key_multibase=kem_kp.public_key_multibase(),
            entity_type=EntityType.AGENT,
            security_level=3,
            hybrid_mode=False,
            service_endpoint="https://agent.acme.com/mcp",
        )
        assert doc.service is not None
        assert len(doc.service) == 1
        assert doc.service[0].type == "SecureMCP"
