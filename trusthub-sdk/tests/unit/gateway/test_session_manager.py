"""Tests for gateway session manager."""

import os

import pytest

from trusthub.crypto.symmetric import AES_KEY_SIZE
from trusthub.gateway.session_manager import SessionManager
from trusthub.transport.handshake import PQuAKEInitiator, PQuAKEResponder
from trusthub.transport.session import SecureSession


class TestSessionManager:
    def test_initial_state(self):
        mgr = SessionManager()
        assert mgr.active_count == 0
        assert mgr.list_sessions() == []

    def test_register_session(self):
        mgr = SessionManager()
        key = os.urandom(AES_KEY_SIZE)
        session = SecureSession("did:a", "did:b", key, key, session_id="test-sid")
        mgr.register_session(session)
        assert mgr.active_count == 1
        assert mgr.get_session("test-sid") is not None

    def test_get_nonexistent_returns_none(self):
        mgr = SessionManager()
        assert mgr.get_session("nonexistent") is None

    def test_close_session(self):
        mgr = SessionManager()
        key = os.urandom(AES_KEY_SIZE)
        session = SecureSession("did:a", "did:b", key, key, session_id="test-sid")
        mgr.register_session(session)
        assert mgr.close_session("test-sid") is True
        assert mgr.active_count == 0
        assert mgr.close_session("test-sid") is False

    def test_expired_session_removed_on_get(self):
        mgr = SessionManager()
        key = os.urandom(AES_KEY_SIZE)
        session = SecureSession("did:a", "did:b", key, key, session_id="test-sid", ttl_seconds=-1)
        mgr.register_session(session)
        assert mgr.get_session("test-sid") is None
        assert mgr.active_count == 0

    def test_cleanup_expired(self):
        mgr = SessionManager()
        key = os.urandom(AES_KEY_SIZE)
        # One active, one expired
        active = SecureSession("did:a", "did:b", key, key, session_id="active")
        expired = SecureSession("did:a", "did:b", key, key, session_id="expired", ttl_seconds=-1)
        mgr.register_session(active)
        mgr.register_session(expired)
        assert mgr.active_count == 2
        removed = mgr.cleanup_expired()
        assert removed == 1
        assert mgr.active_count == 1

    def test_list_sessions(self):
        mgr = SessionManager()
        key = os.urandom(AES_KEY_SIZE)
        session = SecureSession("did:a", "did:b", key, key, session_id="test-sid")
        mgr.register_session(session)
        listing = mgr.list_sessions()
        assert len(listing) == 1
        assert listing[0]["session_id"] == "test-sid"
        assert listing[0]["local_did"] == "did:a"
        assert listing[0]["peer_did"] == "did:b"

    def test_full_handshake_flow(self):
        mgr = SessionManager()

        # Step 1: Agent creates initiator and sends init
        initiator = PQuAKEInitiator("did:trusthub:acme:alice")
        init_msg = initiator.create_init()

        # Step 2: Gateway creates responder and processes init
        responder = mgr.create_responder("did:trusthub:gw:gateway")
        response = mgr.process_init(responder, init_msg)

        # Step 3: Agent processes response
        confirm_msg = initiator.process_response(response, "did:trusthub:gw:gateway")

        # Step 4: Gateway processes confirmation and creates session
        session_id = init_msg["session_id"]
        session = mgr.process_confirm_and_finalize(
            session_id, confirm_msg, "did:trusthub:acme:alice"
        )

        assert session is not None
        assert mgr.active_count == 1
        assert session.peer_did == "did:trusthub:acme:alice"

        # Verify we can look it up
        found = mgr.get_session(session.session_id)
        assert found is not None

    def test_handshake_invalid_session_id(self):
        mgr = SessionManager()
        with pytest.raises(KeyError, match="No pending"):
            mgr.process_confirm_and_finalize("nonexistent", {}, "did:x")
