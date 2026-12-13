"""Trust Hub Decentralized Identifier (DID).

Implements the did:trusthub:<org>:<identifier> method where the identifier
is derived from the SHA3-256 fingerprint of the agent's PQC public key.
"""

from __future__ import annotations

import re

from trusthub.constants import DID_METHOD, DID_PREFIX
from trusthub.crypto.keys import KeyPair
from trusthub.exceptions import InvalidDIDError

# did:trusthub:<org>:<base58-fingerprint>
# org: 1-64 chars, lowercase alphanumeric + hyphens
# identifier: 32-44 chars, base58
_DID_PATTERN = re.compile(
    r"^did:trusthub:([a-z0-9\-]{1,64}):([123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz]{32,44})$"
)

_ORG_PATTERN = re.compile(r"^[a-z0-9\-]{1,64}$")


class TrustHubDID:
    """Represents a did:trusthub:<org>:<identifier> decentralized identifier."""

    __slots__ = ("_did_string", "_org", "_identifier")

    def __init__(self, did_string: str) -> None:
        """Parse and validate a DID string.

        Args:
            did_string: A full DID string like "did:trusthub:acme:7Hj3kQ..."

        Raises:
            InvalidDIDError: If the DID string is malformed.
        """
        match = _DID_PATTERN.fullmatch(did_string)
        if not match:
            raise InvalidDIDError(
                f"Invalid Trust Hub DID: '{did_string}'. "
                f"Expected format: did:trusthub:<org>:<identifier>"
            )
        self._did_string = did_string
        self._org = match.group(1)
        self._identifier = match.group(2)

    @classmethod
    def create(cls, org: str, public_key: bytes) -> TrustHubDID:
        """Create a TrustHubDID from an organization name and a public key.

        Args:
            org: Organization identifier (lowercase alphanumeric + hyphens, 1-64 chars).
            public_key: The PQC public key bytes.

        Returns:
            A new TrustHubDID.
        """
        org = org.lower().strip()
        if not _ORG_PATTERN.fullmatch(org):
            raise InvalidDIDError(
                f"Invalid org identifier: '{org}'. "
                f"Must be 1-64 characters, lowercase alphanumeric and hyphens only."
            )
        fingerprint = KeyPair.compute_fingerprint(public_key)
        did_string = f"{DID_PREFIX}:{org}:{fingerprint}"
        return cls(did_string)

    @property
    def org(self) -> str:
        """The organization segment of the DID."""
        return self._org

    @property
    def identifier(self) -> str:
        """The identifier segment (base58 fingerprint of the public key)."""
        return self._identifier

    @property
    def method(self) -> str:
        """The DID method name."""
        return DID_METHOD

    def key_id(self, fragment: str) -> str:
        """Generate a DID URL with a fragment for referencing verification methods.

        Example: did:trusthub:acme:abc123#key-pqc-1
        """
        return f"{self._did_string}#{fragment}"

    def __str__(self) -> str:
        return self._did_string

    def __repr__(self) -> str:
        return f"TrustHubDID('{self._did_string}')"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, TrustHubDID):
            return self._did_string == other._did_string
        if isinstance(other, str):
            return self._did_string == other
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._did_string)
