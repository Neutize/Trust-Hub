"""ML-KEM (Kyber) key encapsulation mechanism.

Wraps kyber-py to provide post-quantum key exchange for establishing
shared secrets between two parties.
"""

from __future__ import annotations

from kyber_py.ml_kem import ML_KEM_512, ML_KEM_768, ML_KEM_1024

from trusthub.constants import MLKEMLevel
from trusthub.crypto.keys import KeyPair
from trusthub.exceptions import CryptoError, KeyGenerationError

# Map algorithm names to kyber-py implementations
_MLKEM_IMPL = {
    MLKEMLevel.LEVEL_1: ML_KEM_512,
    MLKEMLevel.LEVEL_3: ML_KEM_768,
    MLKEMLevel.LEVEL_5: ML_KEM_1024,
}


class KEMResult:
    """Result of a key encapsulation operation."""

    __slots__ = ("ciphertext", "shared_secret")

    def __init__(self, ciphertext: bytes, shared_secret: bytes) -> None:
        self.ciphertext = ciphertext
        self.shared_secret = shared_secret


class PQCKeyExchange:
    """ML-KEM encapsulate/decapsulate operations wrapping kyber-py."""

    def __init__(self, level: MLKEMLevel = MLKEMLevel.LEVEL_3) -> None:
        self._algorithm = level.value
        self._level = level
        self._impl = _MLKEM_IMPL[level]

    @property
    def algorithm(self) -> str:
        return self._algorithm

    def generate_keypair(self) -> KeyPair:
        """Generate an ML-KEM keypair at the configured security level."""
        try:
            encap_key, decap_key = self._impl.keygen()
            return KeyPair.create(
                algorithm=self._algorithm,
                public_key=bytes(encap_key),
                secret_key=bytes(decap_key),
            )
        except Exception as e:
            raise KeyGenerationError(
                f"Failed to generate {self._algorithm} keypair: {e}"
            ) from e

    def encapsulate(self, peer_public_key: bytes) -> KEMResult:
        """Encapsulate a shared secret using the peer's public key.

        Args:
            peer_public_key: The recipient's ML-KEM encapsulation key.

        Returns:
            KEMResult with ciphertext (to send to peer) and shared_secret.
        """
        try:
            shared_secret, ciphertext = self._impl.encaps(peer_public_key)
            return KEMResult(
                ciphertext=bytes(ciphertext),
                shared_secret=bytes(shared_secret),
            )
        except Exception as e:
            raise CryptoError(f"Key encapsulation failed: {e}") from e

    def decapsulate(self, ciphertext: bytes, secret_key: bytes) -> bytes:
        """Decapsulate to recover the shared secret.

        Args:
            ciphertext: The ciphertext received from the encapsulator.
            secret_key: This party's ML-KEM decapsulation key.

        Returns:
            The shared secret bytes.
        """
        try:
            shared_secret = self._impl.decaps(secret_key, ciphertext)
            return bytes(shared_secret)
        except Exception as e:
            raise CryptoError(f"Key decapsulation failed: {e}") from e

    @staticmethod
    def get_available_algorithms() -> list[str]:
        """Return list of available ML-KEM algorithms."""
        return ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"]
