"""ML-KEM (Kyber) key encapsulation mechanism.

Establishes shared secrets between two parties. ML-KEM-768 and ML-KEM-1024 use the
implementation in OpenSSL, through the ``cryptography`` package. That package does not
offer ML-KEM-512, so the smallest size still uses kyber-py, a pure-Python library its
authors call educational. No Trust Hub security level selects it by default.
"""

from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric import mlkem

from trusthub.constants import MLKEMLevel
from trusthub.crypto.fips import refuse_outside_module
from trusthub.crypto.keys import KeyPair
from trusthub.exceptions import CryptoError, KeyGenerationError

_PRIVATE = {
    MLKEMLevel.LEVEL_3: mlkem.MLKEM768PrivateKey,
    MLKEMLevel.LEVEL_5: mlkem.MLKEM1024PrivateKey,
}
_PUBLIC = {
    MLKEMLevel.LEVEL_3: mlkem.MLKEM768PublicKey,
    MLKEMLevel.LEVEL_5: mlkem.MLKEM1024PublicKey,
}

# Secret keys are stored as the 64-byte seed. Keys made before 2026-12 hold the longer
# expanded form, which OpenSSL cannot load from raw bytes.
_SEED_SIZE = 64


def _kyber_py(level: MLKEMLevel):
    refuse_outside_module("ML-KEM-512, or a key from before December 2026,")
    from kyber_py import ml_kem

    return {
        MLKEMLevel.LEVEL_1: ml_kem.ML_KEM_512,
        MLKEMLevel.LEVEL_3: ml_kem.ML_KEM_768,
        MLKEMLevel.LEVEL_5: ml_kem.ML_KEM_1024,
    }[level]


class KEMResult:
    """Result of a key encapsulation operation."""

    __slots__ = ("ciphertext", "shared_secret")

    def __init__(self, ciphertext: bytes, shared_secret: bytes) -> None:
        self.ciphertext = ciphertext
        self.shared_secret = shared_secret


class PQCKeyExchange:
    """ML-KEM encapsulate and decapsulate operations."""

    def __init__(self, level: MLKEMLevel = MLKEMLevel.LEVEL_3) -> None:
        self._algorithm = level.value
        self._level = level

    @property
    def algorithm(self) -> str:
        return self._algorithm

    def generate_keypair(self) -> KeyPair:
        """Generate an ML-KEM keypair at the configured security level."""
        try:
            if self._level in _PRIVATE:
                key = _PRIVATE[self._level].generate()
                public_key = key.public_key().public_bytes_raw()
                secret_key = key.private_bytes_raw()
            else:
                public_key, secret_key = _kyber_py(self._level).keygen()
            return KeyPair.create(
                algorithm=self._algorithm,
                public_key=bytes(public_key),
                secret_key=bytes(secret_key),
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
            if self._level in _PUBLIC:
                peer = _PUBLIC[self._level].from_public_bytes(peer_public_key)
                shared_secret, ciphertext = peer.encapsulate()
            else:
                shared_secret, ciphertext = _kyber_py(self._level).encaps(peer_public_key)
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
            if self._level in _PRIVATE and len(secret_key) == _SEED_SIZE:
                return _PRIVATE[self._level].from_seed_bytes(secret_key).decapsulate(ciphertext)
            return bytes(_kyber_py(self._level).decaps(secret_key, ciphertext))
        except Exception as e:
            raise CryptoError(f"Key decapsulation failed: {e}") from e

    @staticmethod
    def get_available_algorithms() -> list[str]:
        """Return list of available ML-KEM algorithms."""
        return ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024"]
