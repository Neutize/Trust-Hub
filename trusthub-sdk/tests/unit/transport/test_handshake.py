"""Tests for PQuAKE handshake."""

import pytest

from trusthub import DIDResolver, TrustAgent
from trusthub.exceptions import DecryptionError, HandshakeError, ReplayAttackError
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


class TestProvenIdentity:
    """Nobody in the middle can pose as a registered agent."""

    @staticmethod
    def agents(*names):
        resolver = DIDResolver()
        return resolver, *(
            TrustAgent.create(org="acme", entity_type="agent", resolver=resolver) for _ in names
        )

    @staticmethod
    def side(kind, agent, resolver, did=None):
        return kind(did or agent.did, identity=agent, resolver=resolver)

    def test_both_sides_know_the_other(self):
        resolver, alice, bob = self.agents("alice", "bob")
        one, two = perform_local_handshake(alice, bob, resolver=resolver)
        assert one.peer_verified and one.peer_did == bob.did
        assert two.peer_verified and two.peer_did == alice.did
        assert two.decrypt(one.encrypt(b"hello")) == b"hello"

    def test_without_identities_it_says_unverified(self):
        one, two = perform_local_handshake("did:trusthub:acme:a", "did:trusthub:acme:b")
        assert not one.peer_verified and not two.peer_verified

    def test_someone_posing_as_the_responder_is_refused(self):
        resolver, alice, bob, mallory = self.agents("alice", "bob", "mallory")
        start = self.side(PQuAKEInitiator, alice, resolver)
        fake = self.side(PQuAKEResponder, mallory, resolver)
        answer = fake.process_init(start.create_init()) | {"sender_did": bob.did}
        fake._response["sender_did"] = bob.did  # Mallory signs the changed conversation
        confirm = start.process_response(answer, bob.did)
        with pytest.raises(HandshakeError, match="prove"):
            start.finalize(fake.process_confirm(confirm))
        with pytest.raises(HandshakeError):
            start.finalize({})

    def test_someone_posing_as_the_initiator_is_refused(self):
        resolver, alice, bob, mallory = self.agents("alice", "bob", "mallory")
        fake = PQuAKEInitiator(mallory.did, identity=mallory, resolver=resolver)
        fake._local_did = alice.did
        real = self.side(PQuAKEResponder, bob, resolver)
        confirm = fake.process_response(real.process_init(fake.create_init()), bob.did)
        with pytest.raises(HandshakeError, match="prove"):
            real.process_confirm(confirm)
        with pytest.raises(HandshakeError):
            real.finalize()

    def test_an_unsigned_peer_is_refused(self):
        resolver, alice, bob = self.agents("alice", "bob")
        start = PQuAKEInitiator(alice.did)
        real = self.side(PQuAKEResponder, bob, resolver)
        confirm = start.process_response(real.process_init(start.create_init()), bob.did)
        with pytest.raises(HandshakeError, match="prove"):
            real.process_confirm(confirm)

    def test_a_signature_from_another_conversation_is_refused(self):
        resolver, alice, bob = self.agents("alice", "bob")

        def conversation():
            start = self.side(PQuAKEInitiator, alice, resolver)
            real = self.side(PQuAKEResponder, bob, resolver)
            return real, start.process_response(real.process_init(start.create_init()), bob.did)

        _, earlier = conversation()
        real, confirm = conversation()
        with pytest.raises(HandshakeError):
            real.process_confirm(confirm | {"signature": earlier["signature"]})

    @pytest.mark.parametrize("field", ["kem_ciphertext", "confirm_hmac", "signature", "sender_did"])
    def test_changing_any_part_is_noticed(self, field):
        resolver, alice, bob = self.agents("alice", "bob")
        start = self.side(PQuAKEInitiator, alice, resolver)
        real = self.side(PQuAKEResponder, bob, resolver)
        confirm = start.process_response(real.process_init(start.create_init()), bob.did)
        value = confirm[field]
        confirm[field] = bob.did if field == "sender_did" else bytes([value[0] ^ 1]) + value[1:]
        with pytest.raises(HandshakeError):
            real.process_confirm(confirm)

    def test_messages_cannot_be_repeated(self):
        resolver, alice, bob = self.agents("alice", "bob")
        one, two = perform_local_handshake(alice, bob, resolver=resolver)
        message = one.encrypt(b"pay 100")
        two.decrypt(message)
        with pytest.raises(ReplayAttackError):
            two.decrypt(message)
        with pytest.raises(DecryptionError):  # nor sent back to whoever wrote them
            one.decrypt(one.encrypt(b"pay 100"))

    def test_identity_and_resolver_belong_together(self):
        resolver, alice, bob = self.agents("alice", "bob")
        with pytest.raises(ValueError):
            PQuAKEInitiator(alice.did, identity=alice)
        with pytest.raises(ValueError):
            PQuAKEInitiator(bob.did, identity=alice, resolver=resolver)
