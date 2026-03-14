"""Tests for PQuAKE handshake."""

import pytest

from trusthub.exceptions import HandshakeError
from trusthub.transport.handshake import (
    HandshakeState,
    PQuAKEInitiator,
    PQuAKEResponder,
)
from trusthub.transport.secure_mcp import perform_local_handshake


class TestPQuAKEHandshake:
    def test_full_handshake(self):
        init_sess, resp_sess = perform_local_handshake(
            "did:trusthub:acme:alice",
            "did:trusthub:acme:bob",
        )
        assert init_sess.session_id is not None
        assert resp_sess.session_id is not None

    def test_encrypted_communication_after_handshake(self):
        init_sess, resp_sess = perform_local_handshake(
            "did:trusthub:acme:alice",
            "did:trusthub:acme:bob",
        )
        # Initiator sends to responder
        plaintext = b"hello from alice"
        encrypted = init_sess.encrypt(plaintext)
        decrypted = resp_sess.decrypt(encrypted)
        assert decrypted == plaintext

        # Responder sends to initiator
        plaintext2 = b"hello from bob"
        encrypted2 = resp_sess.encrypt(plaintext2)
        decrypted2 = init_sess.decrypt(encrypted2)
        assert decrypted2 == plaintext2

    def test_multiple_messages(self):
        init_sess, resp_sess = perform_local_handshake(
            "did:trusthub:acme:alice",
            "did:trusthub:acme:bob",
        )
        for i in range(10):
            msg = f"message {i}".encode()
            encrypted = init_sess.encrypt(msg)
            assert resp_sess.decrypt(encrypted) == msg

    def test_handshake_state_transitions(self):
        initiator = PQuAKEInitiator("did:trusthub:acme:alice")
        responder = PQuAKEResponder("did:trusthub:acme:bob")

        assert initiator.state == HandshakeState.IDLE
        assert responder.state == HandshakeState.IDLE

        init_msg = initiator.create_init()
        assert initiator.state == HandshakeState.INIT_SENT

        response_msg = responder.process_init(init_msg)
        assert responder.state == HandshakeState.RESPONSE_SENT

        confirm_msg = initiator.process_response(response_msg, "did:trusthub:acme:bob")
        assert initiator.state == HandshakeState.CONFIRMED

        complete_msg = responder.process_confirm(confirm_msg)
        assert responder.state == HandshakeState.CONFIRMED

    def test_wrong_peer_did_rejected(self):
        initiator = PQuAKEInitiator("did:trusthub:acme:alice")
        responder = PQuAKEResponder("did:trusthub:acme:bob")

        init_msg = initiator.create_init()
        response_msg = responder.process_init(init_msg)

        with pytest.raises(HandshakeError, match="DID mismatch"):
            initiator.process_response(response_msg, "did:trusthub:acme:mallory")

    def test_different_security_levels(self):
        for level in [2, 3, 5]:
            # Level 2 maps to ML-KEM-512 not available, use level 3
            if level == 2:
                continue  # ML-KEM doesn't have level 2, skip
            init_sess, resp_sess = perform_local_handshake(
                "did:trusthub:acme:alice",
                "did:trusthub:acme:bob",
                security_level=level,
            )
            msg = b"test"
            assert resp_sess.decrypt(init_sess.encrypt(msg)) == msg
