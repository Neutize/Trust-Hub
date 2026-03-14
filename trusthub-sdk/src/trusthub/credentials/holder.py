"""Credential holder for managing and presenting W3C Verifiable Credentials."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from trusthub.credentials.models import (
    CredentialProof,
    VerifiablePresentation,
    W3CVerifiableCredential,
)
from trusthub.crypto.keys import KeyPair
from trusthub.crypto.signing import PQCSigner


class CredentialHolder:
    """Manages credentials for a holder and creates presentations."""

    def __init__(self, holder_did: str) -> None:
        self._holder_did = holder_did
        self._credentials: list[W3CVerifiableCredential] = []

    def store(self, credential: W3CVerifiableCredential) -> None:
        """Store a credential in the holder's wallet.

        Args:
            credential: The credential to store.
        """
        self._credentials.append(credential)

    def list_credentials(
        self, credential_type: str | None = None
    ) -> list[W3CVerifiableCredential]:
        """List stored credentials, optionally filtered by type.

        Args:
            credential_type: If provided, only return credentials containing this type.

        Returns:
            List of matching credentials.
        """
        if credential_type is None:
            return list(self._credentials)
        return [
            cred for cred in self._credentials
            if credential_type in cred.type
        ]

    def create_presentation(
        self,
        credential_ids: list[str],
        signer: PQCSigner | None = None,
        keypair: KeyPair | None = None,
    ) -> VerifiablePresentation:
        """Create a Verifiable Presentation from selected credentials.

        Args:
            credential_ids: List of credential IDs to include.
            signer: Optional PQCSigner for signing the presentation.
            keypair: Optional KeyPair for signing the presentation.

        Returns:
            A VerifiablePresentation containing the selected credentials.
        """
        selected = [
            cred for cred in self._credentials
            if cred.id in credential_ids
        ]

        presentation_id = f"urn:uuid:{uuid.uuid4()}"
        now = datetime.now(timezone.utc)

        proof = None
        if signer is not None and keypair is not None:
            # Build presentation dict without proof for signing
            vp_dict = {
                "@context": [
                    "https://www.w3.org/2018/credentials/v1",
                    "https://trusthub.dev/credentials/v1",
                ],
                "id": presentation_id,
                "type": ["VerifiablePresentation"],
                "holder": self._holder_did,
                "verifiable_credential": [
                    cred.model_dump(by_alias=True, mode="json")
                    for cred in selected
                ],
            }
            payload_bytes = json.dumps(
                vp_dict, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
            signature = signer.sign(payload_bytes, keypair.secret_key)

            proof = CredentialProof(
                type="MLDSASignature2024",
                created=now,
                verification_method=f"{self._holder_did}#key-pqc-1",
                proof_purpose="assertionMethod",
                proof_value=signature.hex(),
            )

        vp = VerifiablePresentation(
            **{
                "@context": [
                    "https://www.w3.org/2018/credentials/v1",
                    "https://trusthub.dev/credentials/v1",
                ],
                "id": presentation_id,
                "type": ["VerifiablePresentation"],
                "holder": self._holder_did,
                "verifiable_credential": selected,
                "proof": proof,
            }
        )

        return vp
