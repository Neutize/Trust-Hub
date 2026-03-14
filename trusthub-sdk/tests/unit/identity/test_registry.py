"""Tests for DID registry (SQLite-backed)."""

import tempfile
from pathlib import Path

import pytest

from trusthub.constants import EntityType, MLDSALevel, MLKEMLevel
from trusthub.crypto.kem import PQCKeyExchange
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import DIDNotFoundError
from trusthub.identity.did import TrustHubDID
from trusthub.identity.document import build_did_document
from trusthub.identity.registry import DIDRegistry


@pytest.fixture
def tmp_registry(tmp_path):
    return DIDRegistry(path=tmp_path / "test_registry.db")


def _make_doc(org="acme"):
    signer = PQCSigner(MLDSALevel.LEVEL_3)
    kem = PQCKeyExchange(MLKEMLevel.LEVEL_3)
    sig_kp = signer.generate_keypair()
    kem_kp = kem.generate_keypair()
    did = TrustHubDID.create(org, sig_kp.public_key)
    return build_did_document(
        did_string=str(did),
        controller=str(did),
        pqc_public_key_multibase=sig_kp.public_key_multibase(),
        kem_public_key_multibase=kem_kp.public_key_multibase(),
        entity_type=EntityType.AGENT,
        security_level=3,
        hybrid_mode=False,
    )


class TestDIDRegistry:
    def test_store_and_retrieve(self, tmp_registry):
        doc = _make_doc()
        tmp_registry.store(doc)
        retrieved = tmp_registry.get(doc.id)
        assert retrieved.id == doc.id
        assert retrieved.trust_hub.entity_type == EntityType.AGENT

    def test_get_nonexistent_raises(self, tmp_registry):
        with pytest.raises(DIDNotFoundError):
            tmp_registry.get("did:trusthub:acme:nonexistent")

    def test_list_dids(self, tmp_registry):
        doc1 = _make_doc("org-a")
        doc2 = _make_doc("org-b")
        tmp_registry.store(doc1)
        tmp_registry.store(doc2)
        dids = tmp_registry.list_dids()
        assert len(dids) == 2

    def test_list_dids_filter_by_org(self, tmp_registry):
        tmp_registry.store(_make_doc("org-a"))
        tmp_registry.store(_make_doc("org-b"))
        dids = tmp_registry.list_dids(org="org-a")
        assert len(dids) == 1

    def test_deactivate(self, tmp_registry):
        doc = _make_doc()
        tmp_registry.store(doc)
        tmp_registry.deactivate(doc.id)
        # Deactivated DIDs excluded from list by default
        dids = tmp_registry.list_dids()
        assert len(dids) == 0
        # But included when asked
        dids = tmp_registry.list_dids(include_deactivated=True)
        assert len(dids) == 1

    def test_deactivate_nonexistent_raises(self, tmp_registry):
        with pytest.raises(DIDNotFoundError):
            tmp_registry.deactivate("did:trusthub:acme:nonexistent")

    def test_count(self, tmp_registry):
        tmp_registry.store(_make_doc("org-a"))
        tmp_registry.store(_make_doc("org-a"))
        assert tmp_registry.count() == 2
        assert tmp_registry.count(org="org-a") == 2

    def test_delete(self, tmp_registry):
        doc = _make_doc()
        tmp_registry.store(doc)
        tmp_registry.delete(doc.id)
        assert tmp_registry.count() == 0
