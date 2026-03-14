"""Shared test fixtures."""

import pytest

from trusthub.constants import MLDSALevel, MLKEMLevel
from trusthub.crypto.kem import PQCKeyExchange
from trusthub.crypto.signing import PQCSigner


@pytest.fixture
def signer_l3():
    """ML-DSA Level 3 signer."""
    return PQCSigner(MLDSALevel.LEVEL_3)


@pytest.fixture
def signer_l2():
    """ML-DSA Level 2 signer."""
    return PQCSigner(MLDSALevel.LEVEL_2)


@pytest.fixture
def signer_l5():
    """ML-DSA Level 5 signer."""
    return PQCSigner(MLDSALevel.LEVEL_5)


@pytest.fixture
def kem_l3():
    """ML-KEM Level 3 key exchange."""
    return PQCKeyExchange(MLKEMLevel.LEVEL_3)


@pytest.fixture
def keypair_l3(signer_l3):
    """Pre-generated ML-DSA Level 3 keypair."""
    return signer_l3.generate_keypair()


@pytest.fixture
def kem_keypair_l3(kem_l3):
    """Pre-generated ML-KEM Level 3 keypair."""
    return kem_l3.generate_keypair()
