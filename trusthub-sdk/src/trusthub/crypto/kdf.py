"""Key derivation functions for session key generation."""

from __future__ import annotations

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from trusthub.crypto.symmetric import AES_KEY_SIZE


def derive_session_keys(
    shared_secret: bytes,
    session_id: str,
    key_length: int = AES_KEY_SIZE,
) -> tuple[bytes, bytes]:
    """Derive send and receive keys from a shared secret using HKDF-SHA3-256.

    Args:
        shared_secret: The shared secret from ML-KEM key exchange.
        session_id: Unique session identifier for domain separation.
        key_length: Length of each derived key in bytes (default: 32).

    Returns:
        Tuple of (send_key, receive_key).
    """
    session_bytes = session_id.encode("utf-8")

    send_key = HKDF(
        algorithm=hashes.SHA256(),
        length=key_length,
        salt=None,
        info=b"trusthub-send-" + session_bytes,
    ).derive(shared_secret)

    receive_key = HKDF(
        algorithm=hashes.SHA256(),
        length=key_length,
        salt=None,
        info=b"trusthub-recv-" + session_bytes,
    ).derive(shared_secret)

    return send_key, receive_key


PASSPHRASE_ROUNDS = 1_000_000


def derive_master_key(
    passphrase: str,
    salt: bytes,
    key_length: int = AES_KEY_SIZE,
    rounds: int = PASSPHRASE_ROUNDS,
) -> bytes:
    """Derive the key that protects a keystore from its passphrase, slowly on purpose.

    Uses PBKDF2 with HMAC-SHA-256 (NIST SP 800-132), so that someone who copies the file cannot
    try passphrases quickly.

    Args:
        passphrase: User-provided passphrase.
        salt: Random salt (should be stored alongside the encrypted data).
        key_length: Length of the derived key in bytes.
        rounds: How slow. Stored with the keystore, so it can be raised later.
    """
    return PBKDF2HMAC(hashes.SHA256(), key_length, salt, rounds).derive(passphrase.encode("utf-8"))


def derive_old_master_key(passphrase: str, salt: bytes) -> bytes:
    """Only to open keystores made before 15 December 2026, which are then upgraded."""
    return HKDF(
        algorithm=hashes.SHA256(),
        length=AES_KEY_SIZE,
        salt=salt,
        info=b"trusthub-keystore-master",
    ).derive(passphrase.encode("utf-8"))
