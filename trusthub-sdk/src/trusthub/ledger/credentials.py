"""Credential lifecycle manager for the trust ledger."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone, timedelta

from trusthub.constants import CredentialStatus, LedgerEntryType, RevocationType
from trusthub.crypto.signing import PQCSigner
from trusthub.crypto.keys import KeyPair
from trusthub.exceptions import CredentialExpiredError, CredentialRevokedError
from trusthub.ledger.models import VerifiableCredential, RevocationRecord
from trusthub.ledger.store import LedgerStore


class CredentialManager:
    """Manages credential issuance, verification, and revocation in the ledger."""

    def __init__(self, store: LedgerStore, signer: PQCSigner, keypair: KeyPair) -> None:
        self._store = store
        self._signer = signer
        self._keypair = keypair

    def issue(
        self,
        issuer_did: str,
        subject_did: str,
        credential_type: str,
        claims: dict | None = None,
        ttl_seconds: int | None = None,
    ) -> VerifiableCredential:
        """Issue a new credential and record it in the ledger.

        Args:
            issuer_did: DID of the credential issuer.
            subject_did: DID of the credential subject.
            credential_type: Type of credential (e.g., "AgentCapability").
            claims: Credential claims/attributes.
            ttl_seconds: Time-to-live in seconds. None means no expiry.

        Returns:
            The issued VerifiableCredential.
        """
        credential_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        expiration = now + timedelta(seconds=ttl_seconds) if ttl_seconds else None

        credential = VerifiableCredential(
            credential_id=credential_id,
            issuer_did=issuer_did,
            subject_did=subject_did,
            credential_type=credential_type,
            claims=claims or {},
            issuance_date=now,
            expiration_date=expiration,
            status=CredentialStatus.ACTIVE,
        )

        payload = credential.model_dump(mode="json")
        payload_bytes = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        signed = self._signer.sign(payload_bytes, self._keypair.secret_key)

        self._store.append(
            entry_type=LedgerEntryType.CREDENTIAL,
            issuer_did=issuer_did,
            subject_did=subject_did,
            payload=payload,
            signature=signed.hex(),
        )

        return credential

    def verify(self, credential_id: str) -> bool:
        """Verify a credential is valid (not expired, not revoked).

        Args:
            credential_id: The credential ID to verify.

        Returns:
            True if the credential is valid.

        Raises:
            CredentialExpiredError: If the credential has expired.
            CredentialRevokedError: If the credential has been revoked.
        """
        cred = self._find_credential(credential_id)
        if cred is None:
            return False

        if self.is_revoked(credential_id):
            raise CredentialRevokedError(f"Credential {credential_id} has been revoked")

        if cred.expiration_date and cred.expiration_date <= datetime.now(timezone.utc):
            raise CredentialExpiredError(f"Credential {credential_id} has expired")

        return True

    def revoke(
        self,
        revoker_did: str,
        credential_id: str,
        reason: str = "revoked",
    ) -> RevocationRecord:
        """Revoke a credential.

        Args:
            revoker_did: DID of the entity revoking the credential.
            credential_id: ID of the credential to revoke.
            reason: Reason for revocation.

        Returns:
            The RevocationRecord.
        """
        revocation_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)

        record = RevocationRecord(
            revocation_id=revocation_id,
            revoker_did=revoker_did,
            target_entry_id=credential_id,
            reason=reason,
            revocation_type=RevocationType.CREDENTIAL,
            revoked_at=now,
        )

        self._store.append(
            entry_type=LedgerEntryType.REVOCATION,
            issuer_did=revoker_did,
            subject_did=credential_id,
            payload=record.model_dump(mode="json"),
            signature="",
        )

        return record

    def is_revoked(self, credential_id: str) -> bool:
        """Check if a credential has been revoked."""
        entries = self._store.query(
            subject_did=credential_id,
            entry_type=LedgerEntryType.REVOCATION,
        )
        return len(entries) > 0

    def get_credentials(self, subject_did: str) -> list[VerifiableCredential]:
        """Get all credentials for a subject."""
        entries = self._store.query(
            subject_did=subject_did,
            entry_type=LedgerEntryType.CREDENTIAL,
        )
        credentials = []
        for entry in entries:
            payload = json.loads(entry.payload_json)
            credentials.append(VerifiableCredential(**payload))
        return credentials

    def _find_credential(self, credential_id: str) -> VerifiableCredential | None:
        """Find a credential by ID in the ledger."""
        entries = self._store.query(entry_type=LedgerEntryType.CREDENTIAL)
        for entry in entries:
            payload = json.loads(entry.payload_json)
            if payload.get("credential_id") == credential_id:
                return VerifiableCredential(**payload)
        return None
