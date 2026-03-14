"""AES-256-GCM symmetric encryption for data-at-rest and session payloads."""

from __future__ import annotations

import os
import struct

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from trusthub.exceptions import DecryptionError, EncryptionError

# AES-256-GCM constants
AES_KEY_SIZE = 32  # 256 bits
NONCE_SIZE = 12  # 96 bits (GCM standard)


class AESGCMCipher:
    """AES-256-GCM authenticated encryption."""

    def __init__(self, key: bytes) -> None:
        """Initialize with a 256-bit key.

        Args:
            key: 32-byte AES key.
        """
        if len(key) != AES_KEY_SIZE:
            raise ValueError(f"AES key must be {AES_KEY_SIZE} bytes, got {len(key)}")
        self._aesgcm = AESGCM(key)

    def encrypt(
        self, plaintext: bytes, associated_data: bytes | None = None
    ) -> bytes:
        """Encrypt data with AES-256-GCM.

        Returns nonce || ciphertext (nonce is prepended for convenience).
        """
        try:
            nonce = os.urandom(NONCE_SIZE)
            ciphertext = self._aesgcm.encrypt(nonce, plaintext, associated_data)
            return nonce + ciphertext
        except Exception as e:
            raise EncryptionError(f"AES-256-GCM encryption failed: {e}") from e

    def decrypt(
        self, data: bytes, associated_data: bytes | None = None
    ) -> bytes:
        """Decrypt data encrypted with encrypt().

        Args:
            data: nonce || ciphertext as returned by encrypt().
            associated_data: Must match what was used during encryption.

        Returns:
            The decrypted plaintext.
        """
        if len(data) < NONCE_SIZE + 16:  # nonce + minimum GCM tag
            raise DecryptionError("Ciphertext too short")
        try:
            nonce = data[:NONCE_SIZE]
            ciphertext = data[NONCE_SIZE:]
            return self._aesgcm.decrypt(nonce, ciphertext, associated_data)
        except Exception as e:
            raise DecryptionError(f"AES-256-GCM decryption failed: {e}") from e

    @staticmethod
    def generate_key() -> bytes:
        """Generate a random 256-bit AES key."""
        return os.urandom(AES_KEY_SIZE)


class SequencedCipher:
    """AES-256-GCM cipher with monotonic sequence counter for replay protection.

    Used in secure sessions where message ordering matters.
    """

    def __init__(self, key: bytes, initial_sequence: int = 0) -> None:
        if len(key) != AES_KEY_SIZE:
            raise ValueError(f"AES key must be {AES_KEY_SIZE} bytes, got {len(key)}")
        self._aesgcm = AESGCM(key)
        self._send_sequence = initial_sequence
        self._recv_sequence = initial_sequence

    def encrypt(self, plaintext: bytes, session_id: bytes) -> bytes:
        """Encrypt with sequence-based nonce and session_id as AAD.

        Returns: sequence (8 bytes) || nonce (12 bytes) || ciphertext
        """
        try:
            seq_bytes = struct.pack(">Q", self._send_sequence)
            # Nonce = 4 random bytes + 8 byte sequence counter
            nonce = os.urandom(4) + seq_bytes
            aad = session_id + seq_bytes
            ciphertext = self._aesgcm.encrypt(nonce, plaintext, aad)
            self._send_sequence += 1
            return seq_bytes + nonce + ciphertext
        except Exception as e:
            raise EncryptionError(f"Sequenced encryption failed: {e}") from e

    def decrypt(self, data: bytes, session_id: bytes) -> bytes:
        """Decrypt and verify sequence ordering.

        Args:
            data: sequence || nonce || ciphertext as returned by encrypt().
            session_id: Must match the session used during encryption.
        """
        if len(data) < 8 + NONCE_SIZE + 16:
            raise DecryptionError("Ciphertext too short")
        try:
            seq_bytes = data[:8]
            sequence = struct.unpack(">Q", seq_bytes)[0]
            if sequence < self._recv_sequence:
                from trusthub.exceptions import ReplayAttackError

                raise ReplayAttackError(
                    f"Received sequence {sequence} but expected >= {self._recv_sequence}"
                )
            nonce = data[8 : 8 + NONCE_SIZE]
            ciphertext = data[8 + NONCE_SIZE :]
            aad = session_id + seq_bytes
            plaintext = self._aesgcm.decrypt(nonce, ciphertext, aad)
            self._recv_sequence = sequence + 1
            return plaintext
        except (DecryptionError, Exception) as e:
            if "ReplayAttackError" in type(e).__name__:
                raise
            raise DecryptionError(f"Sequenced decryption failed: {e}") from e
