"""RWA store — storage for RWA governance objects."""

from __future__ import annotations

from pathlib import Path

from trusthub.rwa.models import (
    ComplianceProof,
    PropertyCredential,
    RegulatoryAttestation,
    RWAToken,
    TransferRequest,
)
from trusthub.saved import saved_dict


class RWAStore:
    """Store for RWA governance objects, in a file if ``path`` is given, else in memory.

    Provides CRUD operations and filtered lookups for credentials,
    attestations, tokens, transfers, and compliance proofs.
    """

    def __init__(self, path: Path | None = None) -> None:
        self._credentials: dict[str, PropertyCredential] = saved_dict(path, "credentials", PropertyCredential)
        self._attestations: dict[str, RegulatoryAttestation] = saved_dict(path, "attestations", RegulatoryAttestation)
        self._tokens: dict[str, RWAToken] = saved_dict(path, "tokens", RWAToken)
        self._transfers: dict[str, TransferRequest] = saved_dict(path, "transfers", TransferRequest)
        self._compliance_proofs: dict[str, ComplianceProof] = saved_dict(path, "compliance_proofs", ComplianceProof)

    # ── Credentials ──

    def store_credential(self, credential: PropertyCredential) -> None:
        """Store a property credential."""
        self._credentials[credential.id] = credential

    def get_credential(self, credential_id: str) -> PropertyCredential | None:
        """Get a credential by ID."""
        return self._credentials.get(credential_id)

    def list_credentials(
        self,
        jurisdiction: str | None = None,
        subject_did: str | None = None,
    ) -> list[PropertyCredential]:
        """List credentials with optional filters."""
        results = list(self._credentials.values())
        if jurisdiction is not None:
            results = [c for c in results if c.jurisdiction == jurisdiction]
        if subject_did is not None:
            results = [c for c in results if c.subject_did == subject_did]
        return results

    # ── Attestations ──

    def store_attestation(self, attestation: RegulatoryAttestation) -> None:
        """Store a regulatory attestation."""
        self._attestations[attestation.id] = attestation

    def get_attestation(self, attestation_id: str) -> RegulatoryAttestation | None:
        """Get an attestation by ID."""
        return self._attestations.get(attestation_id)

    def list_attestations(
        self,
        jurisdiction: str | None = None,
        subject_did: str | None = None,
    ) -> list[RegulatoryAttestation]:
        """List attestations with optional filters."""
        results = list(self._attestations.values())
        if jurisdiction is not None:
            results = [a for a in results if a.jurisdiction == jurisdiction]
        if subject_did is not None:
            results = [a for a in results if a.subject_did == subject_did]
        return results

    def get_attestations_for_credential(
        self, credential_id: str
    ) -> list[RegulatoryAttestation]:
        """Get all attestations linked to a specific credential."""
        return [
            a
            for a in self._attestations.values()
            if a.asset_credential_id == credential_id
        ]

    # ── Tokens ──

    def store_token(self, token: RWAToken) -> None:
        """Store a tokenized asset record."""
        self._tokens[token.id] = token

    def get_token(self, token_id: str) -> RWAToken | None:
        """Get a token by ID."""
        return self._tokens.get(token_id)

    def list_tokens(
        self,
        owner_did: str | None = None,
        jurisdiction: str | None = None,
    ) -> list[RWAToken]:
        """List tokens with optional filters."""
        results = list(self._tokens.values())
        if owner_did is not None:
            results = [t for t in results if t.owner_did == owner_did]
        if jurisdiction is not None:
            results = [t for t in results if t.jurisdiction == jurisdiction]
        return results

    # ── Transfers ──

    def store_transfer(self, transfer: TransferRequest) -> None:
        """Store a transfer request."""
        self._transfers[transfer.id] = transfer

    def get_transfer(self, transfer_id: str) -> TransferRequest | None:
        """Get a transfer request by ID."""
        return self._transfers.get(transfer_id)

    def list_transfers(
        self,
        sender_did: str | None = None,
        receiver_did: str | None = None,
    ) -> list[TransferRequest]:
        """List transfer requests with optional filters."""
        results = list(self._transfers.values())
        if sender_did is not None:
            results = [t for t in results if t.sender_did == sender_did]
        if receiver_did is not None:
            results = [t for t in results if t.receiver_did == receiver_did]
        return results

    # ── Compliance Proofs ──

    def store_compliance_proof(self, proof: ComplianceProof) -> None:
        """Store a compliance proof."""
        self._compliance_proofs[proof.id] = proof

    def get_compliance_proof(self, proof_id: str) -> ComplianceProof | None:
        """Get a compliance proof by ID."""
        return self._compliance_proofs.get(proof_id)

    def list_compliance_proofs(
        self,
        transfer_id: str | None = None,
    ) -> list[ComplianceProof]:
        """List compliance proofs with optional filters."""
        results = list(self._compliance_proofs.values())
        if transfer_id is not None:
            results = [p for p in results if p.transfer_id == transfer_id]
        return results

    # ── Stats ──

    def get_stats(self) -> dict:
        """Get store statistics."""
        return {
            "total_credentials": len(self._credentials),
            "total_attestations": len(self._attestations),
            "total_tokens": len(self._tokens),
            "total_transfers": len(self._transfers),
            "total_compliance_proofs": len(self._compliance_proofs),
        }
