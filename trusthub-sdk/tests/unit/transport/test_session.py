"""Tests for SecureSession."""

import os

import pytest

from trusthub.crypto.symmetric import AES_KEY_SIZE
from trusthub.exceptions import DecryptionError
from trusthub.transport.session import SecureSession


class TestSecureSession:
    def _make_session_pair(self):
        send_key = os.urandom(AES_KEY_SIZE)
        recv_key = os.urandom(AES_KEY_SIZE)
        session_id = "test-session-id"
        s1 = SecureSession("did:a", "did:b", send_key, recv_key, session_id=session_id)
        s2 = SecureSession("did:b", "did:a", recv_key, send_key, session_id=session_id)
        return s1, s2

    def test_encrypt_decrypt(self):
        s1, s2 = self._make_session_pair()
        msg = b"secret message"
        encrypted = s1.encrypt(msg)
        assert s2.decrypt(encrypted) == msg

    def test_bidirectional(self):
        s1, s2 = self._make_session_pair()
        assert s2.decrypt(s1.encrypt(b"hello")) == b"hello"
        assert s1.decrypt(s2.encrypt(b"world")) == b"world"

    def test_session_not_expired(self):
        s1, _ = self._make_session_pair()
        assert not s1.is_expired

    def test_expired_session_raises(self):
        s1, _ = self._make_session_pair()
        s1._ttl_seconds = -1  # Force expiration
        with pytest.raises(Exception):
            s1.encrypt(b"test")

    def test_session_properties(self):
        s1, _ = self._make_session_pair()
        assert s1.local_did == "did:a"
        assert s1.peer_did == "did:b"
        assert s1.session_id is not None
        assert s1.created_at is not None
