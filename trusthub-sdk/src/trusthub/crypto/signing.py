"""ML-DSA (Dilithium) signing and verification.

Uses the ML-DSA implementation in OpenSSL, through the ``cryptography`` package.
This module is the only place that directly imports the ML-DSA implementation —
all other modules use PQCSigner for crypto-agility.
"""

from __future__ import annotations

from datetime import datetime, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import mldsa

from trusthub.constants import MLDSALevel
from trusthub.crypto.fips import refuse_outside_module
from trusthub.crypto.keys import KeyPair, SignedMessage
from trusthub.exceptions import (
    InvalidSignatureError,
    KeyGenerationError,
    SigningError,
    VerificationError,
)

_PRIVATE = {
    MLDSALevel.LEVEL_2: mldsa.MLDSA44PrivateKey,
    MLDSALevel.LEVEL_3: mldsa.MLDSA65PrivateKey,
    MLDSALevel.LEVEL_5: mldsa.MLDSA87PrivateKey,
}
_PUBLIC = {
    MLDSALevel.LEVEL_2: mldsa.MLDSA44PublicKey,
    MLDSALevel.LEVEL_3: mldsa.MLDSA65PublicKey,
    MLDSALevel.LEVEL_5: mldsa.MLDSA87PublicKey,
}

# Secret keys are stored as the 32-byte seed. Keys made before 2026-12 hold the much
# longer expanded form, which OpenSSL cannot load from raw bytes.
_SEED_SIZE = 32


def _sign_with_expanded_key(level: MLDSALevel, secret_key: bytes, message: bytes) -> bytes:
    """Sign with an older key. Create a new identity to stop relying on this."""
    refuse_outside_module("Signing with a key from before December 2026")
    from dilithium_py import ml_dsa

    impl = {
        MLDSALevel.LEVEL_2: ml_dsa.ML_DSA_44,
        MLDSALevel.LEVEL_3: ml_dsa.ML_DSA_65,
        MLDSALevel.LEVEL_5: ml_dsa.ML_DSA_87,
    }[level]
    return bytes(impl.sign(secret_key, message))


_LEVEL_BY_KEY_SIZE = {
    1312: MLDSALevel.LEVEL_2, 1952: MLDSALevel.LEVEL_3, 2592: MLDSALevel.LEVEL_5,
}


def verifier_for(public_key: bytes) -> PQCSigner:
    """The right verifier for a key, whatever security level its owner chose."""
    if len(public_key) not in _LEVEL_BY_KEY_SIZE:
        raise InvalidSignatureError("This is not an ML-DSA public key")
    return PQCSigner(_LEVEL_BY_KEY_SIZE[len(public_key)])


class PQCSigner:
    """ML-DSA sign and verify operations."""

    def __init__(self, level: MLDSALevel = MLDSALevel.LEVEL_3) -> None:
        self._algorithm = level.value
        self._level = level

    @property
    def algorithm(self) -> str:
        return self._algorithm

    def generate_keypair(self) -> KeyPair:
        """Generate an ML-DSA keypair at the configured security level."""
        try:
            key = _PRIVATE[self._level].generate()
            return KeyPair.create(
                algorithm=self._algorithm,
                public_key=key.public_key().public_bytes_raw(),
                secret_key=key.private_bytes_raw(),
            )
        except Exception as e:
            raise KeyGenerationError(
                f"Failed to generate {self._algorithm} keypair: {e}"
            ) from e

    def sign(self, message: bytes, secret_key: bytes) -> bytes:
        """Sign a message with an ML-DSA secret key.

        Args:
            message: The message bytes to sign.
            secret_key: The ML-DSA secret key.

        Returns:
            The signature bytes.
        """
        try:
            if len(secret_key) != _SEED_SIZE:
                return _sign_with_expanded_key(self._level, secret_key, message)
            return _PRIVATE[self._level].from_seed_bytes(secret_key).sign(message)
        except Exception as e:
            raise SigningError(f"Failed to sign message: {e}") from e

    def sign_message(self, message: bytes, keypair: KeyPair) -> SignedMessage:
        """Sign a message and return a SignedMessage with metadata."""
        signature = self.sign(message, keypair.secret_key)
        return SignedMessage(
            message=message,
            signature=signature,
            algorithm=self._algorithm,
            signer_fingerprint=keypair.fingerprint,
            timestamp=datetime.now(timezone.utc),
        )

    def verify(self, message: bytes, signature: bytes, public_key: bytes) -> bool:
        """Verify an ML-DSA signature.

        Args:
            message: The original message bytes.
            signature: The signature to verify.
            public_key: The signer's ML-DSA public key.

        Returns:
            True if the signature is valid.

        Raises:
            InvalidSignatureError: If the signature is invalid.
        """
        try:
            _PUBLIC[self._level].from_public_bytes(public_key).verify(signature, message)
            return True
        except InvalidSignature as e:
            raise InvalidSignatureError("Signature does not match") from e
        except Exception as e:
            raise VerificationError(f"Signature verification failed: {e}") from e

    def verify_signed_message(
        self, signed_message: SignedMessage, public_key: bytes
    ) -> bool:
        """Verify a SignedMessage object."""
        return self.verify(signed_message.message, signed_message.signature, public_key)

    @staticmethod
    def get_available_algorithms() -> list[str]:
        """Return list of available ML-DSA algorithms."""
        return ["ML-DSA-44", "ML-DSA-65", "ML-DSA-87"]
