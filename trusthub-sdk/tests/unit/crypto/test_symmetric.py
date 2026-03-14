"""Tests for AES-256-GCM symmetric encryption."""

import pytest

from trusthub.crypto.symmetric import AESGCMCipher, SequencedCipher
from trusthub.exceptions import DecryptionError, ReplayAttackError


class TestAESGCMCipher:
    def test_encrypt_decrypt_roundtrip(self):
        key = AESGCMCipher.generate_key()
        cipher = AESGCMCipher(key)
        plaintext = b"hello trust hub"
        encrypted = cipher.encrypt(plaintext)
        decrypted = cipher.decrypt(encrypted)
        assert decrypted == plaintext

    def test_encrypt_with_aad(self):
        key = AESGCMCipher.generate_key()
        cipher = AESGCMCipher(key)
        plaintext = b"secret data"
        aad = b"session-123"
        encrypted = cipher.encrypt(plaintext, associated_data=aad)
        decrypted = cipher.decrypt(encrypted, associated_data=aad)
        assert decrypted == plaintext

    def test_wrong_aad_fails(self):
        key = AESGCMCipher.generate_key()
        cipher = AESGCMCipher(key)
        encrypted = cipher.encrypt(b"data", associated_data=b"correct-aad")
        with pytest.raises(DecryptionError):
            cipher.decrypt(encrypted, associated_data=b"wrong-aad")

    def test_wrong_key_fails(self):
        key1 = AESGCMCipher.generate_key()
        key2 = AESGCMCipher.generate_key()
        cipher1 = AESGCMCipher(key1)
        cipher2 = AESGCMCipher(key2)
        encrypted = cipher1.encrypt(b"secret")
        with pytest.raises(DecryptionError):
            cipher2.decrypt(encrypted)

    def test_invalid_key_size(self):
        with pytest.raises(ValueError):
            AESGCMCipher(b"too-short")

    def test_truncated_ciphertext(self):
        key = AESGCMCipher.generate_key()
        cipher = AESGCMCipher(key)
        with pytest.raises(DecryptionError):
            cipher.decrypt(b"short")

    def test_generate_key_length(self):
        key = AESGCMCipher.generate_key()
        assert len(key) == 32

    def test_different_encryptions_produce_different_output(self):
        key = AESGCMCipher.generate_key()
        cipher = AESGCMCipher(key)
        e1 = cipher.encrypt(b"same plaintext")
        e2 = cipher.encrypt(b"same plaintext")
        assert e1 != e2  # Different nonces


class TestSequencedCipher:
    def test_encrypt_decrypt_roundtrip(self):
        key = AESGCMCipher.generate_key()
        sender = SequencedCipher(key)
        receiver = SequencedCipher(key)
        session_id = b"session-abc"
        plaintext = b"message 1"
        encrypted = sender.encrypt(plaintext, session_id)
        decrypted = receiver.decrypt(encrypted, session_id)
        assert decrypted == plaintext

    def test_sequence_ordering(self):
        key = AESGCMCipher.generate_key()
        sender = SequencedCipher(key)
        receiver = SequencedCipher(key)
        session_id = b"session-xyz"
        msgs = [sender.encrypt(f"msg {i}".encode(), session_id) for i in range(5)]
        for i, msg in enumerate(msgs):
            decrypted = receiver.decrypt(msg, session_id)
            assert decrypted == f"msg {i}".encode()

    def test_replay_attack_detected(self):
        key = AESGCMCipher.generate_key()
        sender = SequencedCipher(key)
        receiver = SequencedCipher(key)
        session_id = b"session-replay"
        msg0 = sender.encrypt(b"first", session_id)
        msg1 = sender.encrypt(b"second", session_id)
        receiver.decrypt(msg0, session_id)
        receiver.decrypt(msg1, session_id)
        # Replay msg0 — should fail
        with pytest.raises((ReplayAttackError, DecryptionError)):
            receiver.decrypt(msg0, session_id)
