"""Local DID resolution.

Resolves did:trusthub identifiers against the local registry.
Future versions will support remote resolution via the Trust Hub network.
"""

from __future__ import annotations

import base58

from trusthub.crypto.signing import PQCSigner, verifier_for
from trusthub.exceptions import DIDNotFoundError
from trusthub.identity.document import TrustHubDIDDocument


class DIDResolver:
    """Resolves Trust Hub DIDs to their DID documents."""

    def __init__(self) -> None:
        self._cache: dict[str, TrustHubDIDDocument] = {}

    def register(self, document: TrustHubDIDDocument) -> None:
        """Register a DID document for local resolution."""
        self._cache[document.id] = document

    def resolve(self, did_string: str) -> TrustHubDIDDocument:
        """Resolve a DID to its document.

        Args:
            did_string: The DID string to resolve.

        Returns:
            The DID document.

        Raises:
            DIDNotFoundError: If the DID is not found.
        """
        doc = self._cache.get(did_string)
        if doc is None:
            raise DIDNotFoundError(f"DID not found: {did_string}")
        return doc

    def deactivate(self, did_string: str) -> None:
        """Mark a DID as deactivated."""
        doc = self.resolve(did_string)
        # Create updated document with deactivated=True
        updated = doc.model_copy(update={"deactivated": True})
        self._cache[did_string] = updated

    def list_dids(self, org: str | None = None) -> list[str]:
        """List all registered DIDs, optionally filtered by org."""
        dids = list(self._cache.keys())
        if org:
            dids = [d for d in dids if f":{org}:" in d]
        return dids

    def is_registered(self, did_string: str) -> bool:
        """Check if a DID is registered."""
        return did_string in self._cache


def signer_for(did: str, resolver: DIDResolver) -> tuple[PQCSigner, bytes]:
    """Return the verifier and public key for a registered identity."""
    method = resolver.resolve(did).verification_method[0]
    public_key = base58.b58decode(method.public_key_multibase[1:])
    return verifier_for(public_key), public_key
