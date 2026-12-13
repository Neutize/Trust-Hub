"""Keys and signatures made with the earlier pure-Python libraries keep working."""

import pytest
from dilithium_py import ml_dsa
from kyber_py import ml_kem

from trusthub.constants import MLDSALevel, MLKEMLevel
from trusthub.crypto.kem import PQCKeyExchange
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import InvalidSignatureError

OLD_DSA = {
    MLDSALevel.LEVEL_2: ml_dsa.ML_DSA_44,
    MLDSALevel.LEVEL_3: ml_dsa.ML_DSA_65,
    MLDSALevel.LEVEL_5: ml_dsa.ML_DSA_87,
}
OLD_KEM = {
    MLKEMLevel.LEVEL_1: ml_kem.ML_KEM_512,
    MLKEMLevel.LEVEL_3: ml_kem.ML_KEM_768,
    MLKEMLevel.LEVEL_5: ml_kem.ML_KEM_1024,
}


@pytest.mark.parametrize("level", list(MLDSALevel))
def test_signatures_are_interchangeable(level):
    signer, old = PQCSigner(level), OLD_DSA[level]
    old_public, old_secret = old.keygen()
    # An old signature, and an old key used now, both verify
    assert signer.verify(b"m", old.sign(old_secret, b"m"), old_public)
    assert signer.verify(b"m", signer.sign(b"m", old_secret), old_public)
    # A new signature verifies with the old library
    new = signer.generate_keypair()
    assert old.verify(new.public_key, b"m", signer.sign(b"m", new.secret_key))
    with pytest.raises(InvalidSignatureError):
        signer.verify(b"other", signer.sign(b"m", new.secret_key), new.public_key)


@pytest.mark.parametrize("level", list(MLKEMLevel))
def test_key_exchange_is_interchangeable(level):
    kem, old = PQCKeyExchange(level), OLD_KEM[level]
    old_public, old_secret = old.keygen()
    sent = kem.encapsulate(old_public)
    assert old.decaps(old_secret, sent.ciphertext) == sent.shared_secret
    assert kem.decapsulate(sent.ciphertext, old_secret) == sent.shared_secret
    new = kem.generate_keypair()
    secret, ciphertext = old.encaps(new.public_key)
    assert kem.decapsulate(ciphertext, new.secret_key) == secret
