"""PQuAKE handshake — 4-step post-quantum authenticated key exchange.

Implements the handshake protocol for establishing secure sessions
between two TrustAgents using ML-KEM for key exchange.

Give each side its ``identity`` and a ``resolver``: both then sign everything that was exchanged
with their ML-DSA key and check the other's signature. Without them the connection is encrypted,
but nobody has proved who they are, so someone in the middle could pose as either side. Check
``SecureSession.peer_verified``.
"""

from __future__ import annotations

import hashlib
import hmac
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING

from trusthub.constants import SECURITY_LEVEL_TO_MLKEM, MLKEMLevel
from trusthub.crypto.kdf import derive_session_keys
from trusthub.crypto.kem import PQCKeyExchange
from trusthub.exceptions import HandshakeError, TrustHubError
from trusthub.identity.resolver import DIDResolver, signer_for
from trusthub.transport.session import SecureSession

if TYPE_CHECKING:
    from trusthub.agent.trust_agent import TrustAgent


class HandshakeState(str, Enum):
    IDLE = "idle"
    INIT_SENT = "init_sent"
    INIT_RECEIVED = "init_received"
    RESPONSE_SENT = "response_sent"
    CONFIRMED = "confirmed"
    FAILED = "failed"


def _transcript(init: dict, response: dict, last_ciphertext: bytes) -> bytes:
    """Everything both sides must agree on: who, which keys, which session."""
    digest = hashlib.sha3_256(b"trusthub-handshake-v2")
    for part in (
        init["sender_did"], response["sender_did"], init["session_id"],
        init["ephemeral_kem_public_key"], response["ephemeral_kem_public_key"],
        response["kem_ciphertext"], last_ciphertext,
    ):
        data = part.encode() if isinstance(part, str) else bytes(part)
        digest.update(len(data).to_bytes(8, "big") + data)
    return digest.digest()


class _Side:
    """What both sides share: proving who they are, and checking the other."""

    def _set_identity(
        self, local_did: str, identity: TrustAgent | None, resolver: DIDResolver | None
    ) -> None:
        if (identity is None) != (resolver is None):
            raise ValueError("Give both identity and resolver, or neither")
        if identity is not None and identity.did != local_did:
            raise ValueError("The identity does not belong to this DID")
        self._identity, self._resolver = identity, resolver

    def _sign(self, role: bytes, transcript: bytes) -> dict:
        if self._identity is None:
            return {}
        return {"signature": self._identity.sign_message(role + transcript).signature}

    def _check_signature(self, role: bytes, transcript: bytes, message: dict, did: str) -> bool:
        if self._resolver is None:
            return False
        try:
            if self._resolver.resolve(did).deactivated:
                raise HandshakeError("The other side's identity is switched off")
            signer, public_key = signer_for(did, self._resolver)
            signer.verify(role + transcript, message["signature"], public_key)
        except HandshakeError:
            raise
        except (TrustHubError, KeyError, TypeError, ValueError) as e:
            raise HandshakeError("The other side did not prove its identity") from e
        return True


class PQuAKEInitiator(_Side):
    """Initiator side of the PQuAKE handshake."""

    def __init__(
        self,
        local_did: str,
        security_level: int = 3,
        identity: TrustAgent | None = None,
        resolver: DIDResolver | None = None,
    ) -> None:
        self._local_did = local_did
        self._set_identity(local_did, identity, resolver)
        self._transcript = b""
        self._state = HandshakeState.IDLE
        self._session_id = str(uuid.uuid4())

        mlkem_level = SECURITY_LEVEL_TO_MLKEM.get(security_level, MLKEMLevel.LEVEL_3)
        self._kem = PQCKeyExchange(mlkem_level)
        self._ephemeral_kp = self._kem.generate_keypair()
        self._shared_secret_a: bytes | None = None
        self._shared_secret_b: bytes | None = None

    @property
    def state(self) -> HandshakeState:
        return self._state

    @property
    def session_id(self) -> str:
        return self._session_id

    def create_init(self) -> dict:
        """Step 1: Create init message with ephemeral KEM public key."""
        self._state = HandshakeState.INIT_SENT
        self._init = {
            "type": "handshake_init",
            "sender_did": self._local_did,
            "session_id": self._session_id,
            "ephemeral_kem_public_key": self._ephemeral_kp.public_key,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        return dict(self._init)

    def process_response(self, response: dict, peer_did: str) -> dict:
        """Step 3: Process responder's message, send confirmation.

        Args:
            response: The responder's handshake response message.
            peer_did: The expected peer DID.

        Returns:
            Confirmation message to send to the responder.
        """
        if self._state != HandshakeState.INIT_SENT:
            raise HandshakeError(f"Invalid state for process_response: {self._state}")

        if response.get("sender_did") != peer_did:
            raise HandshakeError("Peer DID mismatch in handshake response")

        # Decapsulate responder's shared secret
        self._shared_secret_b = self._kem.decapsulate(
            response["kem_ciphertext"],
            self._ephemeral_kp.secret_key,
        )

        # Encapsulate our shared secret using responder's ephemeral key
        result = self._kem.encapsulate(response["ephemeral_kem_public_key"])
        self._shared_secret_a = result.shared_secret

        # Create confirmation HMAC
        combined = self._shared_secret_a + self._shared_secret_b
        self._transcript = _transcript(self._init, response, result.ciphertext)
        self._peer_did = peer_did
        confirm_hmac = hmac.new(
            combined, b"initiator-confirm" + self._transcript, hashlib.sha3_256
        ).digest()

        self._state = HandshakeState.CONFIRMED
        return {
            "type": "handshake_confirm",
            "sender_did": self._local_did,
            "session_id": self._session_id,
            "kem_ciphertext": result.ciphertext,
            "confirm_hmac": confirm_hmac,
            **self._sign(b"initiator", self._transcript),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def finalize(self, complete_msg: dict) -> SecureSession:
        """Step 4: Verify responder's confirmation and create session."""
        if self._state != HandshakeState.CONFIRMED:
            raise HandshakeError(f"Invalid state for finalize: {self._state}")

        combined = self._shared_secret_a + self._shared_secret_b  # type: ignore[operator]
        expected_hmac = hmac.new(
            combined, b"responder-confirm" + self._transcript, hashlib.sha3_256
        ).digest()

        self._state = HandshakeState.FAILED  # until both checks pass
        if not hmac.compare_digest(complete_msg["confirm_hmac"], expected_hmac):
            raise HandshakeError("Responder confirmation HMAC mismatch")
        verified = self._check_signature(
            b"responder", self._transcript, complete_msg, self._peer_did
        )
        self._state = HandshakeState.CONFIRMED

        # Derive session keys
        master_secret = hashlib.sha3_256(combined).digest()
        send_key, recv_key = derive_session_keys(master_secret, self._session_id)

        return SecureSession(
            local_did=self._local_did,
            peer_did=self._peer_did,
            send_key=send_key,
            receive_key=recv_key,
            session_id=self._session_id,
            peer_verified=verified,
        )


class PQuAKEResponder(_Side):
    """Responder side of the PQuAKE handshake."""

    def __init__(
        self,
        local_did: str,
        security_level: int = 3,
        identity: TrustAgent | None = None,
        resolver: DIDResolver | None = None,
    ) -> None:
        self._local_did = local_did
        self._set_identity(local_did, identity, resolver)
        self._transcript = b""
        self._state = HandshakeState.IDLE

        mlkem_level = SECURITY_LEVEL_TO_MLKEM.get(security_level, MLKEMLevel.LEVEL_3)
        self._kem = PQCKeyExchange(mlkem_level)
        self._ephemeral_kp = self._kem.generate_keypair()
        self._session_id: str | None = None
        self._shared_secret_a: bytes | None = None
        self._shared_secret_b: bytes | None = None

    @property
    def state(self) -> HandshakeState:
        return self._state

    def process_init(self, init_msg: dict) -> dict:
        """Step 2: Process initiator's message, send response.

        Args:
            init_msg: The initiator's handshake init message.

        Returns:
            Response message to send back to the initiator.
        """
        self._session_id = init_msg["session_id"]

        # Encapsulate shared secret using initiator's ephemeral key
        result = self._kem.encapsulate(init_msg["ephemeral_kem_public_key"])
        self._shared_secret_b = result.shared_secret

        self._state = HandshakeState.RESPONSE_SENT
        self._init = dict(init_msg)
        self._response = {
            "type": "handshake_response",
            "sender_did": self._local_did,
            "session_id": self._session_id,
            "ephemeral_kem_public_key": self._ephemeral_kp.public_key,
            "kem_ciphertext": result.ciphertext,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        return dict(self._response)

    def process_confirm(self, confirm_msg: dict) -> dict:
        """Step 4: Process initiator's confirmation, send completion.

        Args:
            confirm_msg: The initiator's confirmation message.

        Returns:
            Completion message and creates the session.
        """
        if self._state != HandshakeState.RESPONSE_SENT:
            raise HandshakeError(f"Invalid state for process_confirm: {self._state}")

        # Decapsulate initiator's shared secret
        self._shared_secret_a = self._kem.decapsulate(
            confirm_msg["kem_ciphertext"],
            self._ephemeral_kp.secret_key,
        )

        # Verify initiator's HMAC
        combined = self._shared_secret_a + self._shared_secret_b  # type: ignore[operator]
        self._transcript = _transcript(self._init, self._response, confirm_msg["kem_ciphertext"])
        expected_hmac = hmac.new(
            combined, b"initiator-confirm" + self._transcript, hashlib.sha3_256
        ).digest()

        self._state = HandshakeState.FAILED  # until both checks pass
        if not hmac.compare_digest(confirm_msg["confirm_hmac"], expected_hmac):
            raise HandshakeError("Initiator confirmation HMAC mismatch")
        self._peer_did = self._init["sender_did"]
        if confirm_msg.get("sender_did") != self._peer_did:
            raise HandshakeError("Peer DID changed during the handshake")
        self._peer_verified = self._check_signature(
            b"initiator", self._transcript, confirm_msg, self._peer_did
        )

        # Create our confirmation HMAC
        confirm_hmac = hmac.new(
            combined, b"responder-confirm" + self._transcript, hashlib.sha3_256
        ).digest()

        self._state = HandshakeState.CONFIRMED
        return {
            "type": "handshake_complete",
            "sender_did": self._local_did,
            "session_id": self._session_id,
            "confirm_hmac": confirm_hmac,
            **self._sign(b"responder", self._transcript),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def finalize(self) -> SecureSession:
        """Create the secure session after successful handshake."""
        if self._state != HandshakeState.CONFIRMED:
            raise HandshakeError(f"Invalid state for finalize: {self._state}")

        combined = self._shared_secret_a + self._shared_secret_b  # type: ignore[operator]
        master_secret = hashlib.sha3_256(combined).digest()
        # Responder's send key = initiator's recv key (and vice versa)
        recv_key, send_key = derive_session_keys(master_secret, self._session_id)  # type: ignore[arg-type]

        return SecureSession(
            local_did=self._local_did,
            peer_did=self._peer_did,
            peer_verified=self._peer_verified,
            send_key=send_key,
            receive_key=recv_key,
            session_id=self._session_id,  # type: ignore[arg-type]
        )
