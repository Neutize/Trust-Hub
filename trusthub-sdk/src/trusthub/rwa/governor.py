"""Tokenization governor — orchestrates RWA governance across jurisdictions."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from trusthub.constants import GENESIS_HASH
from trusthub.crypto.signing import PQCSigner
from trusthub.ledger.store import LedgerStore
from trusthub.rwa.compliance import ComplianceEngine
from trusthub.rwa.models import (
    AssetType,
    ComplianceProof,
    GovernanceRecord,
    GovernanceStatus,
    PropertyCredential,
    RegulatoryAttestation,
    RWAToken,
    TransferDecision,
    TransferRequest,
)
from trusthub.rwa.registry import JurisdictionRegistry
from trusthub.rwa.store import RWAStore
from trusthub.saved import saved_list


class TokenizationGovernor:
    """Main orchestrator for RWA tokenization governance.

    Coordinates jurisdiction registry, compliance engine, credential verification,
    and audit trail to provide end-to-end governance for cross-border tokenized assets.
    """

    def __init__(
        self,
        registry: JurisdictionRegistry | None = None,
        signer: PQCSigner | None = None,
        ledger: LedgerStore | None = None,
        path: Path | None = None,
    ) -> None:
        """With ``path``, everything is kept in that SQLite file, except a ``registry`` you pass."""
        self._registry = registry or JurisdictionRegistry(path)
        self._compliance = ComplianceEngine(self._registry, path=path)
        self._store = RWAStore(path)
        self._signer = signer
        self._ledger = ledger
        self._governance_chain: list[GovernanceRecord] = saved_list(
            path, "governance", GovernanceRecord
        )

    @property
    def record_count(self) -> int:
        """How many changes were recorded."""
        return len(self._governance_chain)

    @property
    def registry(self) -> JurisdictionRegistry:
        """The jurisdiction registry."""
        return self._registry

    @property
    def compliance(self) -> ComplianceEngine:
        """The compliance engine."""
        return self._compliance

    @property
    def store(self) -> RWAStore:
        """The RWA object store."""
        return self._store

    def issue_property_credential(
        self,
        issuer_did: str,
        subject_did: str,
        asset_type: AssetType,
        jurisdiction: str,
        asset_identifier: str,
        **kwargs: Any,
    ) -> PropertyCredential:
        """Issue a property credential attesting asset ownership.

        Validates the jurisdiction exists, creates the credential, computes its
        content hash, optionally signs with PQC, and records in the governance chain.

        Args:
            issuer_did: DID of the issuing registry/authority.
            subject_did: DID of the asset owner.
            asset_type: The type of real-world asset.
            jurisdiction: ISO 3166-1 alpha-2 jurisdiction code.
            asset_identifier: Title deed number, ISIN, or other identifier.
            **kwargs: Additional fields passed to PropertyCredential.

        Returns:
            The signed PropertyCredential.

        Raises:
            ValueError: If the jurisdiction is not registered.
        """
        jur = self._registry.get(jurisdiction)
        if jur is None:
            raise ValueError(f"Jurisdiction '{jurisdiction}' is not registered")

        # Build credential content for hashing
        credential = PropertyCredential(
            asset_type=asset_type,
            issuer_did=issuer_did,
            subject_did=subject_did,
            jurisdiction=jurisdiction,
            asset_identifier=asset_identifier,
            **kwargs,
        )

        # Compute content hash
        content_hash = self._compute_hash(
            json.dumps(
                {
                    "id": credential.id,
                    "asset_type": credential.asset_type.value,
                    "issuer_did": credential.issuer_did,
                    "subject_did": credential.subject_did,
                    "jurisdiction": credential.jurisdiction,
                    "asset_identifier": credential.asset_identifier,
                    "asset_description": credential.asset_description,
                    "valuation": credential.valuation,
                    "valuation_currency": credential.valuation_currency,
                    "issued_at": credential.issued_at.isoformat(),
                },
                sort_keys=True,
            )
        )

        # Sign if signer is available
        signature = ""
        if self._signer is not None:
            sig_bytes = self._signer.sign(
                content_hash.encode("utf-8"),
                b"",  # placeholder — real key would come from a KeyPair
            )
            signature = sig_bytes.hex()

        # Reconstruct with hash and signature
        signed_credential = PropertyCredential(
            id=credential.id,
            asset_type=credential.asset_type,
            issuer_did=credential.issuer_did,
            subject_did=credential.subject_did,
            jurisdiction=credential.jurisdiction,
            asset_identifier=credential.asset_identifier,
            asset_description=credential.asset_description,
            valuation=credential.valuation,
            valuation_currency=credential.valuation_currency,
            issued_at=credential.issued_at,
            expires_at=credential.expires_at,
            credential_hash=content_hash,
            signature=signature,
            status=credential.status,
            metadata=credential.metadata,
        )

        self._store.store_credential(signed_credential)
        self._append_governance_record(
            record_type="credential_issued",
            actor_did=issuer_did,
            subject_id=signed_credential.id,
            jurisdiction=jurisdiction,
            payload={
                "asset_type": asset_type.value,
                "subject_did": subject_did,
                "asset_identifier": asset_identifier,
            },
        )

        return signed_credential

    def submit_attestation(
        self,
        regulator_did: str,
        subject_did: str,
        credential_id: str,
        jurisdiction: str,
        attestation_type: str,
        requirements_met: list[str],
    ) -> RegulatoryAttestation:
        """Submit a regulatory attestation for a credential.

        Validates the regulator DID matches the jurisdiction configuration, creates
        the attestation, optionally signs with PQC, and records in the governance chain.

        Args:
            regulator_did: DID of the regulatory body.
            subject_did: DID of the entity being attested.
            credential_id: ID of the PropertyCredential this attestation covers.
            jurisdiction: ISO 3166-1 alpha-2 jurisdiction code.
            attestation_type: Type of attestation (e.g. "kyc_cleared").
            requirements_met: List of specific requirements satisfied.

        Returns:
            The signed RegulatoryAttestation.

        Raises:
            ValueError: If the jurisdiction is not registered or regulator DID
                does not match the jurisdiction's regulatory body.
        """
        jur = self._registry.get(jurisdiction)
        if jur is None:
            raise ValueError(f"Jurisdiction '{jurisdiction}' is not registered")

        if jur.regulatory_body_did and jur.regulatory_body_did != regulator_did:
            raise ValueError(
                f"Regulator DID '{regulator_did}' does not match jurisdiction "
                f"'{jurisdiction}' regulatory body DID '{jur.regulatory_body_did}'"
            )

        # Verify credential exists
        credential = self._store.get_credential(credential_id)
        if credential is None:
            raise ValueError(f"Credential '{credential_id}' not found")

        attestation = RegulatoryAttestation(
            regulator_did=regulator_did,
            subject_did=subject_did,
            asset_credential_id=credential_id,
            jurisdiction=jurisdiction,
            attestation_type=attestation_type,
            requirements_met=requirements_met,
        )

        # Sign if signer is available
        signature = ""
        if self._signer is not None:
            content = json.dumps(
                {
                    "id": attestation.id,
                    "regulator_did": attestation.regulator_did,
                    "subject_did": attestation.subject_did,
                    "asset_credential_id": attestation.asset_credential_id,
                    "jurisdiction": attestation.jurisdiction,
                    "attestation_type": attestation.attestation_type,
                    "requirements_met": attestation.requirements_met,
                    "issued_at": attestation.issued_at.isoformat(),
                },
                sort_keys=True,
            )
            sig_bytes = self._signer.sign(content.encode("utf-8"), b"")
            signature = sig_bytes.hex()

        signed_attestation = RegulatoryAttestation(
            id=attestation.id,
            regulator_did=attestation.regulator_did,
            subject_did=attestation.subject_did,
            asset_credential_id=attestation.asset_credential_id,
            jurisdiction=attestation.jurisdiction,
            attestation_type=attestation.attestation_type,
            requirements_met=attestation.requirements_met,
            issued_at=attestation.issued_at,
            expires_at=attestation.expires_at,
            signature=signature,
            status=attestation.status,
            metadata=attestation.metadata,
        )

        self._store.store_attestation(signed_attestation)
        self._append_governance_record(
            record_type="attestation_granted",
            actor_did=regulator_did,
            subject_id=signed_attestation.id,
            jurisdiction=jurisdiction,
            payload={
                "attestation_type": attestation_type,
                "subject_did": subject_did,
                "credential_id": credential_id,
                "requirements_met": requirements_met,
            },
        )

        return signed_attestation

    def tokenize(
        self,
        owner_did: str,
        credential_id: str,
        token_standard: str = "",
        chain_id: str = "",
        contract_address: str = "",
    ) -> RWAToken:
        """Create a tokenized asset record backed by a governance-cleared credential.

        Args:
            owner_did: DID of the token owner.
            credential_id: ID of the backing PropertyCredential.
            token_standard: Token standard (e.g. "ERC-3643", "ERC-1400").
            chain_id: Blockchain network identifier.
            contract_address: Smart contract address.

        Returns:
            The created RWAToken.

        Raises:
            ValueError: If the credential is not found or not in cleared status.
        """
        credential = self._store.get_credential(credential_id)
        if credential is None:
            raise ValueError(f"Credential '{credential_id}' not found")

        if credential.status != GovernanceStatus.CLEARED:
            raise ValueError(
                f"Credential '{credential_id}' status is '{credential.status.value}', "
                f"expected 'cleared'"
            )

        attestation_ids = [
            a.id for a in self._store.get_attestations_for_credential(credential_id)
        ]

        token = RWAToken(
            asset_type=credential.asset_type,
            owner_did=owner_did,
            property_credential_id=credential_id,
            jurisdiction=credential.jurisdiction,
            token_standard=token_standard,
            chain_id=chain_id,
            contract_address=contract_address,
            attestation_ids=attestation_ids,
            governance_status=GovernanceStatus.CLEARED,
        )

        self._store.store_token(token)
        self._append_governance_record(
            record_type="token_created",
            actor_did=owner_did,
            subject_id=token.id,
            jurisdiction=credential.jurisdiction,
            payload={
                "credential_id": credential_id,
                "token_standard": token_standard,
                "chain_id": chain_id,
                "contract_address": contract_address,
            },
        )

        return token

    def request_transfer(
        self,
        asset_credential_id: str,
        sender_did: str,
        receiver_did: str,
        source_jurisdiction: str,
        target_jurisdiction: str,
    ) -> TransferDecision:
        """Execute the cross-border governance flow for an asset transfer.

        Steps:
        1. Create a TransferRequest
        2. Retrieve the credential and attestations from the store
        3. Run compliance evaluation across both jurisdictions
        4. If all checks pass, generate a ComplianceProof with Merkle root
        5. Sign the proof with PQC (if signer available)
        6. Record governance record
        7. Return the TransferDecision

        Args:
            asset_credential_id: ID of the PropertyCredential being transferred.
            sender_did: DID of the current asset owner.
            receiver_did: DID of the intended new owner.
            source_jurisdiction: Jurisdiction the asset is transferring from.
            target_jurisdiction: Jurisdiction the asset is transferring to.

        Returns:
            A TransferDecision with the governance evaluation result.

        Raises:
            ValueError: If the credential is not found.
        """
        credential = self._store.get_credential(asset_credential_id)
        if credential is None:
            raise ValueError(f"Credential '{asset_credential_id}' not found")

        request = TransferRequest(
            asset_credential_id=asset_credential_id,
            sender_did=sender_did,
            receiver_did=receiver_did,
            source_jurisdiction=source_jurisdiction,
            target_jurisdiction=target_jurisdiction,
        )
        self._store.store_transfer(request)

        attestations = self._store.get_attestations_for_credential(asset_credential_id)
        decision = self._compliance.evaluate_transfer(request, credential, attestations)

        # Generate compliance proof if checks passed
        compliance_proof_id = ""
        if decision.status == GovernanceStatus.CLEARED:
            proof = self._build_compliance_proof(request, credential, attestations, decision)
            self._store.store_compliance_proof(proof)
            compliance_proof_id = proof.id

        # Update decision with proof ID
        final_decision = TransferDecision(
            transfer_id=decision.transfer_id,
            status=decision.status,
            compliance_proof_id=compliance_proof_id,
            source_checks=decision.source_checks,
            target_checks=decision.target_checks,
            federation_verified=decision.federation_verified,
            reasons=decision.reasons,
            decided_at=decision.decided_at,
        )

        record_type = (
            "transfer_completed"
            if decision.status == GovernanceStatus.CLEARED
            else "transfer_rejected"
        )

        self._append_governance_record(
            record_type=record_type,
            actor_did=sender_did,
            subject_id=request.id,
            jurisdiction=source_jurisdiction,
            payload={
                "credential_id": asset_credential_id,
                "receiver_did": receiver_did,
                "target_jurisdiction": target_jurisdiction,
                "status": decision.status.value,
                "compliance_proof_id": compliance_proof_id,
            },
        )

        return final_decision

    def get_compliance_proof(self, proof_id: str) -> ComplianceProof | None:
        """Retrieve a compliance proof by ID.

        Args:
            proof_id: The compliance proof ID.

        Returns:
            The ComplianceProof, or None if not found.
        """
        return self._store.get_compliance_proof(proof_id)

    def verify_governance_chain(self) -> dict:
        """Verify the integrity of the governance audit chain.

        Checks that each record's hash correctly chains from the previous record.

        Returns:
            A dict with "valid" (bool), "total_records" (int), and "errors" (list).
        """
        errors: list[str] = []
        previous_hash = GENESIS_HASH

        for i, record in enumerate(self._governance_chain):
            if record.previous_hash != previous_hash:
                errors.append(
                    f"Record {i} ({record.id}): previous_hash mismatch — "
                    f"expected '{previous_hash}', got '{record.previous_hash}'"
                )

            expected_hash = self._compute_record_hash(record)
            if record.record_hash != expected_hash:
                errors.append(
                    f"Record {i} ({record.id}): record_hash mismatch — "
                    f"expected '{expected_hash}', got '{record.record_hash}'"
                )

            previous_hash = record.record_hash

        return {
            "valid": len(errors) == 0,
            "total_records": len(self._governance_chain),
            "errors": errors,
        }

    def _build_compliance_proof(
        self,
        request: TransferRequest,
        credential: PropertyCredential,
        attestations: list[RegulatoryAttestation],
        decision: TransferDecision,
    ) -> ComplianceProof:
        """Build a Merkle-provable compliance proof for a cleared transfer."""
        # Collect all check hashes for Merkle tree
        all_checks = decision.source_checks + decision.target_checks
        leaf_hashes = [
            self._compute_hash(json.dumps(check, sort_keys=True, default=str))
            for check in all_checks
        ]

        # Build simple Merkle tree
        merkle_root = self._compute_merkle_root(leaf_hashes)

        proof = ComplianceProof(
            transfer_id=request.id,
            source_jurisdiction=request.source_jurisdiction,
            target_jurisdiction=request.target_jurisdiction,
            property_credential_id=credential.id,
            attestation_ids=[a.id for a in attestations],
            policy_decisions=all_checks,
            merkle_root=merkle_root,
            merkle_proof=leaf_hashes,
            all_checks_passed=True,
        )

        # Sign proof if signer available
        signature = ""
        if self._signer is not None:
            sig_bytes = self._signer.sign(merkle_root.encode("utf-8"), b"")
            signature = sig_bytes.hex()

        signed_proof = ComplianceProof(
            id=proof.id,
            transfer_id=proof.transfer_id,
            source_jurisdiction=proof.source_jurisdiction,
            target_jurisdiction=proof.target_jurisdiction,
            property_credential_id=proof.property_credential_id,
            attestation_ids=proof.attestation_ids,
            policy_decisions=proof.policy_decisions,
            merkle_root=proof.merkle_root,
            merkle_proof=proof.merkle_proof,
            all_checks_passed=proof.all_checks_passed,
            created_at=proof.created_at,
            signature=signature,
        )

        return signed_proof

    def _append_governance_record(
        self,
        record_type: str,
        actor_did: str,
        subject_id: str,
        jurisdiction: str = "",
        payload: dict | None = None,
    ) -> GovernanceRecord:
        """Append a record to the governance audit chain.

        Each record includes the hash of the previous record, forming a
        tamper-evident chain. Optionally signed with PQC.

        Args:
            record_type: Type of governance event.
            actor_did: DID of the actor performing the action.
            subject_id: ID of the credential/attestation/transfer involved.
            jurisdiction: Jurisdiction code, if applicable.
            payload: Additional data for the record.

        Returns:
            The appended GovernanceRecord.
        """
        previous_hash = (
            self._governance_chain[-1].record_hash
            if self._governance_chain
            else GENESIS_HASH
        )

        record = GovernanceRecord(
            record_type=record_type,
            actor_did=actor_did,
            subject_id=subject_id,
            jurisdiction=jurisdiction,
            payload=payload or {},
            previous_hash=previous_hash,
        )

        # Compute record hash
        record_hash = self._compute_record_hash(record)

        # Sign if signer available
        signature = ""
        if self._signer is not None:
            sig_bytes = self._signer.sign(record_hash.encode("utf-8"), b"")
            signature = sig_bytes.hex()

        # Reconstruct with hash and signature
        chained_record = GovernanceRecord(
            id=record.id,
            record_type=record.record_type,
            actor_did=record.actor_did,
            subject_id=record.subject_id,
            jurisdiction=record.jurisdiction,
            payload=record.payload,
            previous_hash=record.previous_hash,
            record_hash=record_hash,
            signature=signature,
            created_at=record.created_at,
        )

        self._governance_chain.append(chained_record)
        return chained_record

    def _compute_record_hash(self, record: GovernanceRecord) -> str:
        """Compute the hash for a governance record (excluding record_hash and signature)."""
        content = json.dumps(
            {
                "id": record.id,
                "record_type": record.record_type,
                "actor_did": record.actor_did,
                "subject_id": record.subject_id,
                "jurisdiction": record.jurisdiction,
                "payload": record.payload,
                "previous_hash": record.previous_hash,
                "created_at": record.created_at.isoformat(),
            },
            sort_keys=True,
            default=str,
        )
        return self._compute_hash(content)

    @staticmethod
    def _compute_hash(data: str) -> str:
        """Compute a SHA3-256 hash of the given data.

        Args:
            data: The string data to hash.

        Returns:
            Hex-encoded SHA3-256 digest.
        """
        return hashlib.sha3_256(data.encode("utf-8")).hexdigest()

    @staticmethod
    def _compute_merkle_root(leaf_hashes: list[str]) -> str:
        """Compute a simple Merkle root from a list of leaf hashes.

        Args:
            leaf_hashes: List of hex-encoded leaf hashes.

        Returns:
            Hex-encoded Merkle root hash.
        """
        if not leaf_hashes:
            return hashlib.sha3_256(b"").hexdigest()

        level = leaf_hashes[:]
        while len(level) > 1:
            next_level: list[str] = []
            for i in range(0, len(level), 2):
                left = level[i]
                right = level[i + 1] if i + 1 < len(level) else left
                combined = hashlib.sha3_256(
                    (left + right).encode("utf-8")
                ).hexdigest()
                next_level.append(combined)
            level = next_level

        return level[0]
