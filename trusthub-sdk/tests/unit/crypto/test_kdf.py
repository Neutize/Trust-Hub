"""Tests for key derivation functions."""

import os

from trusthub.crypto.kdf import derive_master_key, derive_session_keys


class TestDeriveSessionKeys:
    def test_produces_two_different_keys(self):
        secret = os.urandom(32)
        send_key, recv_key = derive_session_keys(secret, "session-1")
        assert send_key != recv_key
        assert len(send_key) == 32
        assert len(recv_key) == 32

    def test_deterministic_output(self):
        secret = os.urandom(32)
        k1 = derive_session_keys(secret, "session-1")
        k2 = derive_session_keys(secret, "session-1")
        assert k1 == k2

    def test_different_sessions_different_keys(self):
        secret = os.urandom(32)
        k1 = derive_session_keys(secret, "session-1")
        k2 = derive_session_keys(secret, "session-2")
        assert k1 != k2

    def test_different_secrets_different_keys(self):
        k1 = derive_session_keys(os.urandom(32), "session-1")
        k2 = derive_session_keys(os.urandom(32), "session-1")
        assert k1 != k2


class TestDeriveMasterKey:
    def test_produces_correct_length(self):
        salt = os.urandom(16)
        key = derive_master_key("my-passphrase", salt)
        assert len(key) == 32

    def test_deterministic_with_same_salt(self):
        salt = os.urandom(16)
        k1 = derive_master_key("passphrase", salt)
        k2 = derive_master_key("passphrase", salt)
        assert k1 == k2

    def test_different_salts_different_keys(self):
        k1 = derive_master_key("passphrase", os.urandom(16))
        k2 = derive_master_key("passphrase", os.urandom(16))
        assert k1 != k2

    def test_different_passphrases_different_keys(self):
        salt = os.urandom(16)
        k1 = derive_master_key("passphrase-1", salt)
        k2 = derive_master_key("passphrase-2", salt)
        assert k1 != k2
