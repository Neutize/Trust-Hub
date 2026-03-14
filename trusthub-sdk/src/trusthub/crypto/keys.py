"""Key pair models and utilities."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone

import base58
from pydantic import BaseModel, ConfigDict


class KeyPair(BaseModel):
    """An asymmetric key pair with metadata."""

    model_config = ConfigDict(frozen=True)

    algorithm: str
    public_key: bytes
    secret_key: bytes
    created_at: datetime
    fingerprint: str

    @classmethod
    def create(cls, algorithm: str, public_key: bytes, secret_key: bytes) -> KeyPair:
        """Create a KeyPair with auto-generated fingerprint and timestamp."""
        fingerprint = cls.compute_fingerprint(public_key)
        return cls(
            algorithm=algorithm,
            public_key=public_key,
            secret_key=secret_key,
            created_at=datetime.now(timezone.utc),
            fingerprint=fingerprint,
        )

    @staticmethod
    def compute_fingerprint(public_key: bytes) -> str:
        """Compute a base58-encoded SHA3-256 fingerprint of a public key."""
        digest = hashlib.sha3_256(public_key).digest()
        return base58.b58encode(digest).decode("ascii")

    def public_key_multibase(self) -> str:
        """Return public key as multibase base58btc-encoded string for DID documents."""
        return "z" + base58.b58encode(self.public_key).decode("ascii")


class HybridKeyPair(BaseModel):
    """Combined ECC + PQC key pair for hybrid mode."""

    model_config = ConfigDict(frozen=True)

    pqc_keypair: KeyPair
    ecc_keypair: KeyPair
    security_level: int
    created_at: datetime

    @property
    def fingerprint(self) -> str:
        """Fingerprint derived from PQC public key (the primary identity key)."""
        return self.pqc_keypair.fingerprint


class SignedMessage(BaseModel):
    """A message with its cryptographic signature."""

    model_config = ConfigDict(frozen=True)

    message: bytes
    signature: bytes
    algorithm: str
    signer_fingerprint: str
    timestamp: datetime


class HybridSignature(BaseModel):
    """Combined ECC + PQC signature."""

    model_config = ConfigDict(frozen=True)

    pqc_signature: bytes
    pqc_algorithm: str
    ecc_signature: bytes
    ecc_algorithm: str
