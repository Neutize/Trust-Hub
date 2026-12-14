"""Secure session — an established encrypted channel between two agents."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from trusthub.constants import DEFAULT_SESSION_TTL_SECONDS
from trusthub.crypto.symmetric import SequencedCipher
from trusthub.exceptions import SessionExpiredError


class SecureSession:
    """An established encrypted channel between two TrustAgents."""

    def __init__(
        self,
        local_did: str,
        peer_did: str,
        send_key: bytes,
        receive_key: bytes,
        ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS,
        session_id: str | None = None,
        peer_verified: bool = False,
    ) -> None:
        self.peer_verified = peer_verified  # the other side proved its identity by signing
        self._session_id = session_id or str(uuid.uuid4())
        self._local_did = local_did
        self._peer_did = peer_did
        self._created_at = datetime.now(timezone.utc)
        self._ttl_seconds = ttl_seconds
        self._send_cipher = SequencedCipher(send_key)
        self._recv_cipher = SequencedCipher(receive_key)

    @property
    def session_id(self) -> str:
        return self._session_id

    @property
    def local_did(self) -> str:
        return self._local_did

    @property
    def peer_did(self) -> str:
        return self._peer_did

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def is_expired(self) -> bool:
        elapsed = (datetime.now(timezone.utc) - self._created_at).total_seconds()
        return elapsed > self._ttl_seconds

    def _check_expired(self) -> None:
        if self.is_expired:
            raise SessionExpiredError(
                f"Session {self._session_id} expired after {self._ttl_seconds}s"
            )

    def encrypt(self, plaintext: bytes) -> bytes:
        """Encrypt data for sending to the peer."""
        self._check_expired()
        return self._send_cipher.encrypt(plaintext, self._session_id.encode())

    def decrypt(self, ciphertext: bytes) -> bytes:
        """Decrypt data received from the peer."""
        self._check_expired()
        return self._recv_cipher.decrypt(ciphertext, self._session_id.encode())
