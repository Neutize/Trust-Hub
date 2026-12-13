"""Credential issuance using W3C Verifiable Credentials."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone

from trusthub.constants import CREDENTIAL_CONTEXT_TRUSTHUB, LedgerEntryType
from trusthub.credentials.models import CredentialProof, W3CVerifiableCredential
from trusthub.crypto.keys import KeyPair
from trusthub.crypto.signing import PQCSigner
from trusthub.ledger.store import LedgerStore


class CredentialIssuer:
    """Issues W3C Verifiable Credentials with PQC proofs."""

    def __init__(
        self,
        signer: PQCSigner,
        keypair: KeyPair,
        ledger_store: LedgerStore | None = None,
    ) -> None:
        self._signer = signer
        self._keypair = keypair
        self._ledger_store = ledger_store

    def issue(
        self,
        issuer_did: str,
        subject_did: str,
        credential_types: list[str],
        claims: dict,
        ttl_seconds: int | None = None,
    ) -> W3CVerifiableCredential:
        """Issue a signed W3C Verifiable Credential.

        Args:
            issuer_did: DID of the credential issuer.
            subject_did: DID of the credential subject.
            credential_types: List of credential type strings.
            claims: Claims about the subject (arbitrary key-value pairs).
            ttl_seconds: Optional time-to-live in seconds.

        Returns:
            A signed W3CVerifiableCredential.
        """
        now = datetime.now(timezone.utc)
        expiration = now + timedelta(seconds=ttl_seconds) if ttl_seconds else None

        credential_subject = {"id": subject_did, **claims}

        # Build credential without proof first
        vc = W3CVerifiableCredential(
            **{
                "@context": [
                    "https://www.w3.org/2018/credentials/v1",
                    CREDENTIAL_CONTEXT_TRUSTHUB,
                ],
                "id": f"urn:uuid:{uuid.uuid4()}",
                "type": ["VerifiableCredential", *credential_types],
                "issuer": issuer_did,
                "issuance_date": now,
                "expiration_date": expiration,
                "credential_subject": credential_subject,
                "proof": None,
                "status": "active",
            }
        )

        # Sign the credential (serialize without proof)
        vc_dict = vc.model_dump(by_alias=True, mode="json", exclude={"proof"})
        payload_bytes = json.dumps(vc_dict, sort_keys=True, separators=(",", ":")).encode("utf-8")
        signature = self._signer.sign(payload_bytes, self._keypair.secret_key)

        proof = CredentialProof(
            type="MLDSASignature2024",
            created=now,
            verification_method=f"{issuer_did}#key-pqc-1",
            proof_purpose="assertionMethod",
            proof_value=signature.hex(),
        )

        # Reconstruct credential with proof
        signed_vc = vc.model_copy(update={"proof": proof})

        # Record in ledger if store provided
        if self._ledger_store is not None:
            self._ledger_store.append(
                entry_type=LedgerEntryType.CREDENTIAL,
                issuer_did=issuer_did,
                subject_did=subject_did,
                payload=signed_vc.model_dump(by_alias=True, mode="json"),
                signature=signature.hex(),
            )

        return signed_vc

    def batch_issue(
        self,
        issuer_did: str,
        subjects: list[dict],
    ) -> list[W3CVerifiableCredential]:
        """Issue multiple credentials in batch.

        Args:
            issuer_did: DID of the credential issuer.
            subjects: List of dicts, each with: subject_did, credential_types, claims.

        Returns:
            List of signed W3CVerifiableCredentials.
        """
        results = []
        for subject in subjects:
            vc = self.issue(
                issuer_did=issuer_did,
                subject_did=subject["subject_did"],
                credential_types=subject["credential_types"],
                claims=subject["claims"],
            )
            results.append(vc)
        return results
