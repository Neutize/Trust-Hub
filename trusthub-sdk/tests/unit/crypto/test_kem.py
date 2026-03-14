"""Tests for ML-KEM key encapsulation mechanism."""

import pytest

from trusthub.constants import MLKEMLevel
from trusthub.crypto.kem import PQCKeyExchange
from trusthub.exceptions import CryptoError


class TestPQCKeyExchange:
    """Tests for PQCKeyExchange across all security levels."""

    @pytest.mark.parametrize("level", list(MLKEMLevel))
    def test_generate_keypair(self, level):
        kem = PQCKeyExchange(level)
        kp = kem.generate_keypair()
        assert kp.algorithm == level.value
        assert len(kp.public_key) > 0
        assert len(kp.secret_key) > 0

    @pytest.mark.parametrize("level", list(MLKEMLevel))
    def test_encap_decap_roundtrip(self, level):
        kem = PQCKeyExchange(level)
        kp = kem.generate_keypair()
        result = kem.encapsulate(kp.public_key)
        shared_secret = kem.decapsulate(result.ciphertext, kp.secret_key)
        assert result.shared_secret == shared_secret

    def test_different_keypairs_different_secrets(self, kem_l3):
        kp1 = kem_l3.generate_keypair()
        kp2 = kem_l3.generate_keypair()
        r1 = kem_l3.encapsulate(kp1.public_key)
        r2 = kem_l3.encapsulate(kp2.public_key)
        assert r1.shared_secret != r2.shared_secret

    def test_wrong_key_decap_fails(self, kem_l3):
        kp1 = kem_l3.generate_keypair()
        kp2 = kem_l3.generate_keypair()
        result = kem_l3.encapsulate(kp1.public_key)
        # Decapsulating with wrong key should produce a different secret (ML-KEM implicit reject)
        wrong_secret = kem_l3.decapsulate(result.ciphertext, kp2.secret_key)
        assert wrong_secret != result.shared_secret

    def test_get_available_algorithms(self):
        algos = PQCKeyExchange.get_available_algorithms()
        assert len(algos) > 0
        assert all(a.startswith("ML-KEM") for a in algos)

    def test_shared_secret_length(self, kem_l3, kem_keypair_l3):
        result = kem_l3.encapsulate(kem_keypair_l3.public_key)
        assert len(result.shared_secret) == 32  # ML-KEM shared secret is always 32 bytes
