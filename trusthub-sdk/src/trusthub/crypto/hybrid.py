"""Hybrid ECC + PQC signing for transition-period security.

Combines classical ECC (P-384) signatures with ML-DSA post-quantum
signatures. Both signatures must verify for the overall verification to pass.
This "belt and suspenders" approach ensures security even if one scheme is broken.
"""

from __future__ import annotations

from datetime import datetime, timezone

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils

from trusthub.constants import ECCCurve, MLDSALevel, SECURITY_LEVEL_TO_ECC
from trusthub.crypto.keys import HybridKeyPair, HybridSignature, KeyPair
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import (
    InvalidSignatureError,
    KeyGenerationError,
    SigningError,
    VerificationError,
)

_ECC_CURVE_MAP = {
    ECCCurve.P256: ec.SECP256R1(),
    ECCCurve.P384: ec.SECP384R1(),
}

# Keys made before 15 December 2026 may use P-256
_HASH_FOR = {"secp256r1": hashes.SHA256(), "secp384r1": hashes.SHA384()}

_ECC_HASH_MAP = {
    ECCCurve.P256: hashes.SHA256(),
    ECCCurve.P384: hashes.SHA384(),
}


class HybridSigner:
    """Combined ECC + ML-DSA signing. Both signatures must verify."""

    def __init__(
        self,
        pqc_level: MLDSALevel = MLDSALevel.LEVEL_3,
        ecc_curve: ECCCurve | None = None,
    ) -> None:
        self._pqc = PQCSigner(pqc_level)
        # Determine ECC curve from security level if not specified
        level_num = {
            MLDSALevel.LEVEL_2: 2,
            MLDSALevel.LEVEL_3: 3,
            MLDSALevel.LEVEL_5: 5,
        }[pqc_level]
        self._ecc_curve = ecc_curve or SECURITY_LEVEL_TO_ECC[level_num]
        self._security_level = level_num

    def generate_keypair(self) -> HybridKeyPair:
        """Generate both ECC and PQC key pairs."""
        try:
            pqc_keypair = self._pqc.generate_keypair()

            ecc_private = ec.generate_private_key(_ECC_CURVE_MAP[self._ecc_curve])
            ecc_public_bytes = ecc_private.public_key().public_bytes(
                serialization.Encoding.DER,
                serialization.PublicFormat.SubjectPublicKeyInfo,
            )
            ecc_private_bytes = ecc_private.private_bytes(
                serialization.Encoding.DER,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
            ecc_keypair = KeyPair.create(
                algorithm=self._ecc_curve.value,
                public_key=ecc_public_bytes,
                secret_key=ecc_private_bytes,
            )

            return HybridKeyPair(
                pqc_keypair=pqc_keypair,
                ecc_keypair=ecc_keypair,
                security_level=self._security_level,
                created_at=datetime.now(timezone.utc),
            )
        except KeyGenerationError:
            raise
        except Exception as e:
            raise KeyGenerationError(f"Hybrid keypair generation failed: {e}") from e

    def sign(self, message: bytes, hybrid_keypair: HybridKeyPair) -> HybridSignature:
        """Sign a message with both ECC and PQC keys."""
        try:
            # PQC signature
            pqc_sig = self._pqc.sign(message, hybrid_keypair.pqc_keypair.secret_key)

            # ECC signature
            ecc_private = serialization.load_der_private_key(
                hybrid_keypair.ecc_keypair.secret_key, password=None
            )
            ecc_sig = ecc_private.sign(  # type: ignore[union-attr]
                message,
                ec.ECDSA(utils.Prehashed(hashes.SHA256()))
                if False
                else ec.ECDSA(_ECC_HASH_MAP[self._ecc_curve]),
            )

            return HybridSignature(
                pqc_signature=pqc_sig,
                pqc_algorithm=self._pqc.algorithm,
                ecc_signature=ecc_sig,
                ecc_algorithm=self._ecc_curve.value,
            )
        except SigningError:
            raise
        except Exception as e:
            raise SigningError(f"Hybrid signing failed: {e}") from e

    def verify(
        self,
        message: bytes,
        signature: HybridSignature,
        hybrid_keypair: HybridKeyPair,
    ) -> bool:
        """Verify both ECC and PQC signatures. Both must pass."""
        # Verify PQC
        try:
            self._pqc.verify(
                message, signature.pqc_signature, hybrid_keypair.pqc_keypair.public_key
            )
        except (InvalidSignatureError, VerificationError):
            raise InvalidSignatureError("PQC signature verification failed")

        # Verify ECC
        try:
            ecc_public = serialization.load_der_public_key(
                hybrid_keypair.ecc_keypair.public_key
            )
            ecc_public.verify(  # type: ignore[union-attr]
                signature.ecc_signature,
                message,
                ec.ECDSA(_HASH_FOR[ecc_public.curve.name]),  # type: ignore[union-attr]
            )
        except InvalidSignatureError:
            raise
        except Exception as e:
            raise InvalidSignatureError(
                f"ECC signature verification failed: {e}"
            ) from e

        return True
