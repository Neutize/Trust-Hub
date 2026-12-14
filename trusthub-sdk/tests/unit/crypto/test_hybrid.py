"""Tests for hybrid ECC + PQC signing."""

import pytest

from trusthub.constants import MLDSALevel
from trusthub.crypto.hybrid import HybridSigner
from trusthub.exceptions import InvalidSignatureError


class TestHybridSigner:
    @pytest.mark.parametrize("level", [MLDSALevel.LEVEL_2, MLDSALevel.LEVEL_3, MLDSALevel.LEVEL_5])
    def test_generate_keypair(self, level):
        signer = HybridSigner(pqc_level=level)
        kp = signer.generate_keypair()
        assert kp.pqc_keypair.algorithm == level.value
        assert len(kp.ecc_keypair.public_key) > 0
        assert kp.fingerprint  # Derived from PQC key

    def test_sign_verify_roundtrip(self):
        signer = HybridSigner()
        kp = signer.generate_keypair()
        message = b"hybrid signed message"
        signature = signer.sign(message, kp)
        assert signer.verify(message, signature, kp) is True

    def test_tampered_message_fails(self):
        signer = HybridSigner()
        kp = signer.generate_keypair()
        signature = signer.sign(b"original", kp)
        with pytest.raises(InvalidSignatureError):
            signer.verify(b"tampered", signature, kp)

    def test_tampered_pqc_signature_fails(self):
        signer = HybridSigner()
        kp = signer.generate_keypair()
        message = b"test message"
        sig = signer.sign(message, kp)
        # Tamper with PQC signature
        from trusthub.crypto.keys import HybridSignature
        tampered = HybridSignature(
            pqc_signature=b"\x00" * len(sig.pqc_signature),
            pqc_algorithm=sig.pqc_algorithm,
            ecc_signature=sig.ecc_signature,
            ecc_algorithm=sig.ecc_algorithm,
        )
        with pytest.raises(InvalidSignatureError):
            signer.verify(message, tampered, kp)

    def test_tampered_ecc_signature_fails(self):
        signer = HybridSigner()
        kp = signer.generate_keypair()
        message = b"test message"
        sig = signer.sign(message, kp)
        from trusthub.crypto.keys import HybridSignature
        tampered = HybridSignature(
            pqc_signature=sig.pqc_signature,
            pqc_algorithm=sig.pqc_algorithm,
            ecc_signature=b"\x00" * len(sig.ecc_signature),
            ecc_algorithm=sig.ecc_algorithm,
        )
        with pytest.raises(InvalidSignatureError):
            signer.verify(message, tampered, kp)

    def test_wrong_keypair_fails(self):
        signer = HybridSigner()
        kp1 = signer.generate_keypair()
        kp2 = signer.generate_keypair()
        message = b"signed by kp1"
        sig = signer.sign(message, kp1)
        with pytest.raises(InvalidSignatureError):
            signer.verify(message, sig, kp2)

    def test_new_keys_do_not_use_p256_but_older_ones_still_verify(self):
        from trusthub.constants import ECCCurve

        new, old = HybridSigner(), HybridSigner(ecc_curve=ECCCurve.P256)
        keys, old_keys = new.generate_keypair(), old.generate_keypair()
        assert keys.ecc_keypair.algorithm != old_keys.ecc_keypair.algorithm
        assert new.verify(b"hello", old.sign(b"hello", old_keys), old_keys)
