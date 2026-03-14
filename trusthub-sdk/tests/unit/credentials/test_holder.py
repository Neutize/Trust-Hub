"""Tests for CredentialHolder."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from trusthub.constants import MLDSALevel
from trusthub.credentials.holder import CredentialHolder
from trusthub.credentials.models import W3CVerifiableCredential
from trusthub.crypto.signing import PQCSigner

HOLDER_DID = "did:trusthub:acme:holder1"


def _make_vc(vc_id: str, vc_types: list[str] | None = None) -> W3CVerifiableCredential:
    now = datetime.now(timezone.utc)
    return W3CVerifiableCredential(
        id=vc_id,
        type=vc_types or ["VerifiableCredential"],
        issuer="did:trusthub:acme:issuer1",
        issuance_date=now,
        credential_subject={"id": "did:trusthub:acme:subject1"},
    )


class TestCredentialHolder:
    def test_store_credential(self) -> None:
        holder = CredentialHolder(holder_did=HOLDER_DID)
        vc = _make_vc("urn:uuid:store-test")
        holder.store(vc)
        assert len(holder.list_credentials()) == 1

    def test_list_credentials(self) -> None:
        holder = CredentialHolder(holder_did=HOLDER_DID)
        holder.store(_make_vc("urn:uuid:c1"))
        holder.store(_make_vc("urn:uuid:c2"))
        creds = holder.list_credentials()
        assert len(creds) == 2

    def test_list_credentials_by_type(self) -> None:
        holder = CredentialHolder(holder_did=HOLDER_DID)
        holder.store(
            _make_vc("urn:uuid:cap1", ["VerifiableCredential", "AgentCapability"])
        )
        holder.store(
            _make_vc("urn:uuid:id1", ["VerifiableCredential", "IdentityCredential"])
        )
        caps = holder.list_credentials(credential_type="AgentCapability")
        assert len(caps) == 1
        assert caps[0].id == "urn:uuid:cap1"

    def test_create_presentation(self) -> None:
        holder = CredentialHolder(holder_did=HOLDER_DID)
        vc = _make_vc("urn:uuid:present")
        holder.store(vc)
        vp = holder.create_presentation(credential_ids=["urn:uuid:present"])
        assert len(vp.verifiable_credential) == 1
        assert vp.holder == HOLDER_DID
        assert "VerifiablePresentation" in vp.type
        assert vp.proof is None

    def test_create_signed_presentation(self) -> None:
        signer = PQCSigner(MLDSALevel.LEVEL_3)
        keypair = signer.generate_keypair()

        holder = CredentialHolder(holder_did=HOLDER_DID)
        vc = _make_vc("urn:uuid:signed-present")
        holder.store(vc)
        vp = holder.create_presentation(
            credential_ids=["urn:uuid:signed-present"],
            signer=signer,
            keypair=keypair,
        )
        assert vp.proof is not None
        assert len(vp.proof.proof_value) > 0
        # Verify it's valid hex
        bytes.fromhex(vp.proof.proof_value)

    def test_holder_empty(self) -> None:
        holder = CredentialHolder(holder_did=HOLDER_DID)
        assert holder.list_credentials() == []
        vp = holder.create_presentation(credential_ids=["nonexistent"])
        assert len(vp.verifiable_credential) == 0
