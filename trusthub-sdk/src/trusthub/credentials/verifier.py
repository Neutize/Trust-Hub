"""Credential verification for W3C Verifiable Credentials."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import base58

from trusthub.constants import LedgerEntryType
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
from trusthub.ledger.store import LedgerStore


class CredentialVerifier:
    """Verifies W3C Verifiable Credentials and Presentations."""

    def __init__(
        self,
        resolver: DIDResolver,
        signer: PQCSigner,
        ledger_store: LedgerStore | None = None,
    ) -> None:
        self._resolver = resolver
        self._signer = signer
        self._ledger_store = ledger_store

    def verify(self, credential: W3CVerifiableCredential) -> bool:
        """Verify a W3C Verifiable Credential.

        Checks:
        - Proof exists
        - Not expired
        - Issuer DID resolves
        - Signature is valid against issuer's public key
        - Not revoked (if ledger_store provided)

        Args:
            credential: The credential to verify.

        Returns:
            True if the credential is valid.

        Raises:
            VerificationError: If proof is missing or signature verification fails.
            CredentialExpiredError: If the credential has expired.
            DIDNotFoundError: If the issuer DID cannot be resolved.
            InvalidSignatureError: If the signature is invalid.
            CredentialRevokedError: If the credential has been revoked.
        """
        # Check proof exists
        if credential.proof is None:
            return False

        # Check expiration
        if credential.expiration_date is not None:
            if credential.expiration_date <= datetime.now(timezone.utc):
                raise CredentialExpiredError(
                    f"Credential {credential.id} has expired"
                )

        # Resolve issuer DID document
        doc = self._resolver.resolve(credential.issuer)

        # Get public key from DID document
        vm = doc.verification_method[0]
        pk_multibase = vm.public_key_multibase
        # Multibase: strip 'z' prefix, then base58 decode
        public_key_bytes = base58.b58decode(pk_multibase[1:])

        # Reconstruct the VC payload without proof
        vc_dict = credential.model_dump(by_alias=True, mode="json", exclude={"proof"})
        payload_bytes = json.dumps(vc_dict, sort_keys=True, separators=(",", ":")).encode("utf-8")

        # Verify signature
        signature_bytes = bytes.fromhex(credential.proof.proof_value)
        self._signer.verify(payload_bytes, signature_bytes, public_key_bytes)

        # Check revocation status in ledger
        if self._ledger_store is not None:
            revocations = self._ledger_store.query(
                subject_did=credential.id,
                entry_type=LedgerEntryType.REVOCATION,
            )
            if len(revocations) > 0:
                raise CredentialRevokedError(
                    f"Credential {credential.id} has been revoked"
                )

        return True

    def verify_presentation(
        self, presentation: VerifiablePresentation
    ) -> dict:
        """Verify all credentials in a Verifiable Presentation.

        Args:
            presentation: The presentation to verify.

        Returns:
            Dict with "valid" (bool) and "results" (list of per-credential results).
        """
        results = []
        all_valid = True

        for cred in presentation.verifiable_credential:
            try:
                valid = self.verify(cred)
                results.append({"credential_id": cred.id, "valid": valid})
                if not valid:
                    all_valid = False
            except Exception as e:
                all_valid = False
                results.append({
                    "credential_id": cred.id,
                    "valid": False,
                    "error": str(e),
                })

        return {"valid": all_valid, "results": results}
