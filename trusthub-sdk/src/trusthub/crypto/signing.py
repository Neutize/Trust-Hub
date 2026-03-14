"""ML-DSA (Dilithium) signing and verification.

Wraps dilithium-py to provide a clean interface for post-quantum digital signatures.
This module is the only place that directly imports the ML-DSA implementation —
all other modules use PQCSigner for crypto-agility.
"""

from __future__ import annotations

from datetime import datetime, timezone

from dilithium_py.ml_dsa import ML_DSA_44, ML_DSA_65, ML_DSA_87

from trusthub.constants import MLDSALevel
from trusthub.crypto.keys import KeyPair, SignedMessage
from trusthub.exceptions import (
    InvalidSignatureError,
    KeyGenerationError,
    SigningError,
    VerificationError,
)

# Map algorithm names to dilithium-py implementations
_MLDSA_IMPL = {
    MLDSALevel.LEVEL_2: ML_DSA_44,
    MLDSALevel.LEVEL_3: ML_DSA_65,
    MLDSALevel.LEVEL_5: ML_DSA_87,
}


class PQCSigner:
    """ML-DSA sign/verify operations wrapping dilithium-py."""

    def __init__(self, level: MLDSALevel = MLDSALevel.LEVEL_3) -> None:
        self._algorithm = level.value
        self._level = level
        self._impl = _MLDSA_IMPL[level]

    @property
    def algorithm(self) -> str:
        return self._algorithm

    def generate_keypair(self) -> KeyPair:
        """Generate an ML-DSA keypair at the configured security level."""
        try:
            public_key, secret_key = self._impl.keygen()
            return KeyPair.create(
                algorithm=self._algorithm,
                public_key=bytes(public_key),
                secret_key=bytes(secret_key),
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
            signature = self._impl.sign(secret_key, message)
            return bytes(signature)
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
            is_valid = self._impl.verify(public_key, message, signature)
            if not is_valid:
                raise InvalidSignatureError("Signature verification returned false")
            return True
        except InvalidSignatureError:
            raise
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
