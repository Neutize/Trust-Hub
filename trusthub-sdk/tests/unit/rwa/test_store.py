"""Tests for the RWA in-memory store."""

import pytest

from trusthub.rwa.models import (
    AssetType,
    ComplianceProof,
    GovernanceStatus,
    PropertyCredential,
    RegulatoryAttestation,
    RWAToken,
    TransferRequest,
)
from trusthub.rwa.store import RWAStore


@pytest.fixture
def store():
    return RWAStore()


def _credential(**overrides) -> PropertyCredential:
    defaults = dict(
        asset_type=AssetType.REAL_ESTATE,
        issuer_did="did:trusthub:ke:cma",
        subject_did="did:trusthub:ke:owner1",
        jurisdiction="KE",
        asset_identifier="TITLE-NBI-001",
    )
    defaults.update(overrides)
    return PropertyCredential(**defaults)


def _attestation(**overrides) -> RegulatoryAttestation:
    defaults = dict(
        regulator_did="did:trusthub:ke:cma",
        subject_did="did:trusthub:ke:owner1",
        asset_credential_id="cred-abc",
        jurisdiction="KE",
        attestation_type="kyc_cleared",
    )
    defaults.update(overrides)
    return RegulatoryAttestation(**defaults)


def _token(**overrides) -> RWAToken:
    defaults = dict(
        asset_type=AssetType.REAL_ESTATE,
        owner_did="did:trusthub:ke:owner1",
        property_credential_id="cred-abc",
        jurisdiction="KE",
    )
    defaults.update(overrides)
    return RWAToken(**defaults)


def _transfer(**overrides) -> TransferRequest:
    defaults = dict(
        asset_credential_id="cred-abc",
        sender_did="did:trusthub:ke:owner1",
        receiver_did="did:trusthub:ae:buyer1",
        source_jurisdiction="KE",
        target_jurisdiction="AE",
    )
    defaults.update(overrides)
    return TransferRequest(**defaults)


def _proof(**overrides) -> ComplianceProof:
    defaults = dict(
        transfer_id="tx-001",
        source_jurisdiction="KE",
        target_jurisdiction="AE",
        property_credential_id="cred-abc",
    )
    defaults.update(overrides)
    return ComplianceProof(**defaults)


class TestCredentialStorage:
    def test_store_and_get_credential(self, store):
        cred = _credential()
        store.store_credential(cred)
        retrieved = store.get_credential(cred.id)
        assert retrieved is not None
        assert retrieved.id == cred.id
        assert retrieved.asset_identifier == "TITLE-NBI-001"

    def test_get_nonexistent_credential(self, store):
        assert store.get_credential("nonexistent") is None

    def test_list_credentials(self, store):
        store.store_credential(_credential())
        store.store_credential(_credential())
        assert len(store.list_credentials()) == 2

    def test_list_credentials_filter_jurisdiction(self, store):
        store.store_credential(_credential(jurisdiction="KE"))
        store.store_credential(_credential(jurisdiction="AE"))
        store.store_credential(_credential(jurisdiction="KE"))
        ke_creds = store.list_credentials(jurisdiction="KE")
        assert len(ke_creds) == 2

    def test_list_credentials_filter_subject(self, store):
        store.store_credential(_credential(subject_did="did:a"))
        store.store_credential(_credential(subject_did="did:b"))
        results = store.list_credentials(subject_did="did:a")
        assert len(results) == 1
        assert results[0].subject_did == "did:a"


class TestAttestationStorage:
    def test_store_and_get_attestation(self, store):
        att = _attestation()
        store.store_attestation(att)
        retrieved = store.get_attestation(att.id)
        assert retrieved is not None
        assert retrieved.attestation_type == "kyc_cleared"

    def test_get_nonexistent_attestation(self, store):
        assert store.get_attestation("nonexistent") is None

    def test_list_attestations(self, store):
        store.store_attestation(_attestation())
        store.store_attestation(_attestation())
        assert len(store.list_attestations()) == 2

    def test_list_attestations_filter_jurisdiction(self, store):
        store.store_attestation(_attestation(jurisdiction="KE"))
        store.store_attestation(_attestation(jurisdiction="AE"))
        results = store.list_attestations(jurisdiction="KE")
        assert len(results) == 1

    def test_get_attestations_for_credential(self, store):
        store.store_attestation(_attestation(asset_credential_id="cred-1"))
        store.store_attestation(_attestation(asset_credential_id="cred-1"))
        store.store_attestation(_attestation(asset_credential_id="cred-2"))
        results = store.get_attestations_for_credential("cred-1")
        assert len(results) == 2


class TestTokenStorage:
    def test_store_and_get_token(self, store):
        token = _token()
        store.store_token(token)
        retrieved = store.get_token(token.id)
        assert retrieved is not None
        assert retrieved.asset_type == AssetType.REAL_ESTATE

    def test_get_nonexistent_token(self, store):
        assert store.get_token("nonexistent") is None

    def test_list_tokens(self, store):
        store.store_token(_token())
        store.store_token(_token())
        assert len(store.list_tokens()) == 2

    def test_list_tokens_filter_owner(self, store):
        store.store_token(_token(owner_did="did:owner1"))
        store.store_token(_token(owner_did="did:owner2"))
        results = store.list_tokens(owner_did="did:owner1")
        assert len(results) == 1

    def test_list_tokens_filter_jurisdiction(self, store):
        store.store_token(_token(jurisdiction="KE"))
        store.store_token(_token(jurisdiction="AE"))
        results = store.list_tokens(jurisdiction="KE")
        assert len(results) == 1


class TestTransferStorage:
    def test_store_and_get_transfer(self, store):
        transfer = _transfer()
        store.store_transfer(transfer)
        retrieved = store.get_transfer(transfer.id)
        assert retrieved is not None
        assert retrieved.source_jurisdiction == "KE"

    def test_get_nonexistent_transfer(self, store):
        assert store.get_transfer("nonexistent") is None

    def test_list_transfers_filter_sender(self, store):
        store.store_transfer(_transfer(sender_did="did:alice"))
        store.store_transfer(_transfer(sender_did="did:bob"))
        results = store.list_transfers(sender_did="did:alice")
        assert len(results) == 1

    def test_list_transfers_filter_receiver(self, store):
        store.store_transfer(_transfer(receiver_did="did:charlie"))
        store.store_transfer(_transfer(receiver_did="did:dave"))
        results = store.list_transfers(receiver_did="did:charlie")
        assert len(results) == 1


class TestComplianceProofStorage:
    def test_store_and_get_proof(self, store):
        proof = _proof()
        store.store_compliance_proof(proof)
        retrieved = store.get_compliance_proof(proof.id)
        assert retrieved is not None
        assert retrieved.transfer_id == "tx-001"

    def test_get_nonexistent_proof(self, store):
        assert store.get_compliance_proof("nonexistent") is None

    def test_list_proofs_filter_transfer(self, store):
        store.store_compliance_proof(_proof(transfer_id="tx-001"))
        store.store_compliance_proof(_proof(transfer_id="tx-002"))
        store.store_compliance_proof(_proof(transfer_id="tx-001"))
        results = store.list_compliance_proofs(transfer_id="tx-001")
        assert len(results) == 2


class TestStoreStats:
    def test_get_stats_empty(self, store):
        stats = store.get_stats()
        assert stats["total_credentials"] == 0
        assert stats["total_attestations"] == 0
        assert stats["total_tokens"] == 0
        assert stats["total_transfers"] == 0
        assert stats["total_compliance_proofs"] == 0

    def test_get_stats_populated(self, store):
        store.store_credential(_credential())
        store.store_attestation(_attestation())
        store.store_attestation(_attestation())
        store.store_token(_token())
        store.store_transfer(_transfer())
        store.store_compliance_proof(_proof())
        stats = store.get_stats()
        assert stats["total_credentials"] == 1
        assert stats["total_attestations"] == 2
        assert stats["total_tokens"] == 1
        assert stats["total_transfers"] == 1
        assert stats["total_compliance_proofs"] == 1
