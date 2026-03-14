"""Tests for ML-DSA signing and verification."""

import pytest

from trusthub.constants import MLDSALevel
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import InvalidSignatureError, VerificationError


class TestPQCSigner:
    """Tests for PQCSigner across all security levels."""

    @pytest.mark.parametrize("level", list(MLDSALevel))
    def test_generate_keypair(self, level):
        signer = PQCSigner(level)
        kp = signer.generate_keypair()
        assert kp.algorithm == level.value
        assert len(kp.public_key) > 0
        assert len(kp.secret_key) > 0
        assert kp.fingerprint
        assert kp.created_at is not None

    @pytest.mark.parametrize("level", list(MLDSALevel))
    def test_sign_verify_roundtrip(self, level):
        signer = PQCSigner(level)
        kp = signer.generate_keypair()
        message = b"Trust Hub test message"
        signature = signer.sign(message, kp.secret_key)
        assert signer.verify(message, signature, kp.public_key) is True

    def test_invalid_signature_rejected(self, signer_l3, keypair_l3):
        message = b"original message"
        signature = signer_l3.sign(message, keypair_l3.secret_key)
        with pytest.raises((InvalidSignatureError, VerificationError)):
            signer_l3.verify(b"tampered message", signature, keypair_l3.public_key)

    def test_wrong_key_rejected(self, signer_l3):
        kp1 = signer_l3.generate_keypair()
        kp2 = signer_l3.generate_keypair()
        message = b"signed by kp1"
        signature = signer_l3.sign(message, kp1.secret_key)
        with pytest.raises((InvalidSignatureError, VerificationError)):
            signer_l3.verify(message, signature, kp2.public_key)

    def test_sign_message_returns_signed_message(self, signer_l3, keypair_l3):
        message = b"hello world"
        signed = signer_l3.sign_message(message, keypair_l3)
        assert signed.message == message
        assert signed.algorithm == "ML-DSA-65"
        assert signed.signer_fingerprint == keypair_l3.fingerprint
        assert len(signed.signature) > 0

    def test_verify_signed_message(self, signer_l3, keypair_l3):
        message = b"verify this"
        signed = signer_l3.sign_message(message, keypair_l3)
        assert signer_l3.verify_signed_message(signed, keypair_l3.public_key) is True

    def test_different_messages_different_signatures(self, signer_l3, keypair_l3):
        sig1 = signer_l3.sign(b"message one", keypair_l3.secret_key)
        sig2 = signer_l3.sign(b"message two", keypair_l3.secret_key)
        assert sig1 != sig2

    def test_get_available_algorithms(self):
        algos = PQCSigner.get_available_algorithms()
        assert len(algos) > 0
        assert all(a.startswith("ML-DSA") for a in algos)

    def test_keypair_fingerprint_deterministic(self, signer_l3):
        kp = signer_l3.generate_keypair()
        from trusthub.crypto.keys import KeyPair
        fp1 = KeyPair.compute_fingerprint(kp.public_key)
        fp2 = KeyPair.compute_fingerprint(kp.public_key)
        assert fp1 == fp2

    def test_keypair_multibase_encoding(self, keypair_l3):
        mb = keypair_l3.public_key_multibase()
        assert mb.startswith("z")
        assert len(mb) > 10
