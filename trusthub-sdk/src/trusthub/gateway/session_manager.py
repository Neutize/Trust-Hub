"""Session manager — lifecycle management for PQuAKE secure sessions."""

from __future__ import annotations

import time

from trusthub.constants import DEFAULT_SESSION_TTL_SECONDS, SECURITY_LEVEL_TO_MLKEM, MLKEMLevel
from trusthub.transport.handshake import PQuAKEInitiator, PQuAKEResponder
from trusthub.transport.session import SecureSession


HANDSHAKE_SECONDS = 60
MAX_PENDING = 100
MAX_SESSIONS = 1_000


class SessionManager:
    """Manages active secure sessions between agents and the gateway.

    Wraps the PQuAKE handshake and SecureSession lifecycle with
    lookup, expiry checking, and cleanup.
    """

    def __init__(self, ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS) -> None:
        self._sessions: dict[str, SecureSession] = {}
        self._initiators: dict[str, PQuAKEInitiator] = {}
        self._responders: dict[str, PQuAKEResponder] = {}
        self._started: dict[str, float] = {}
        self._ttl_seconds = ttl_seconds

    @property
    def active_count(self) -> int:
        return len(self._sessions)

    def list_sessions(self) -> list[dict]:
        """List all active sessions with metadata."""
        result = []
        for sid, session in self._sessions.items():
            result.append({
                "session_id": sid,
                "local_did": session.local_did,
                "peer_did": session.peer_did,
                "created_at": session.created_at.isoformat(),
                "is_expired": session.is_expired,
            })
        return result

    def create_responder(
        self,
        local_did: str,
        security_level: int = 3,
    ) -> PQuAKEResponder:
        """Create a responder for an incoming handshake."""
        responder = PQuAKEResponder(local_did, security_level=security_level)
        return responder

    def process_init(
        self,
        responder: PQuAKEResponder,
        init_msg: dict,
    ) -> dict:
        """Process handshake init and store responder keyed by session_id."""
        session_id = init_msg["session_id"]
        if not isinstance(session_id, str) or not 1 <= len(session_id) <= 128:
            raise ValueError("session_id must have 1 to 128 characters")
        self._drop_old_handshakes()
        if len(self._responders) >= MAX_PENDING or len(self._sessions) >= MAX_SESSIONS:
            raise ValueError("Too many open sessions. Try again in a minute.")
        if session_id in self._responders or session_id in self._sessions:
            raise ValueError("This session_id is in use")
        response = responder.process_init(init_msg)
        self._responders[session_id] = responder
        self._started[session_id] = time.monotonic()
        return response

    def process_confirm_and_finalize(
        self,
        session_id: str,
        confirm_msg: dict,
        peer_did: str,
    ) -> SecureSession:
        """Process handshake confirmation and create the secure session."""
        responder = self._responders.pop(session_id, None)
        self._started.pop(session_id, None)
        if responder is None:
            raise KeyError(f"No pending handshake for session {session_id}")

        complete_msg = responder.process_confirm(confirm_msg)
        session = responder.finalize()
        # Fix peer_did (responder.finalize() leaves it empty)
        session._peer_did = peer_did
        self._sessions[session.session_id] = session
        return session

    def get_session(self, session_id: str) -> SecureSession | None:
        """Look up a session, returning None if not found or expired."""
        session = self._sessions.get(session_id)
        if session is None:
            return None
        if session.is_expired:
            del self._sessions[session_id]
            return None
        return session

    def close_session(self, session_id: str) -> bool:
        """Explicitly close a session. Returns True if it existed."""
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def cleanup_expired(self) -> int:
        """Remove all expired sessions. Returns count of removed sessions."""
        expired = [sid for sid, s in self._sessions.items() if s.is_expired]
        for sid in expired:
            del self._sessions[sid]

        self._drop_old_handshakes()
        return len(expired)

    def _drop_old_handshakes(self) -> None:
        """Forget handshakes nobody finished, and expired sessions when there are many."""
        old = time.monotonic() - HANDSHAKE_SECONDS
        for sid in [s for s, started in self._started.items() if started < old]:
            del self._started[sid]
            self._responders.pop(sid, None)
        if len(self._sessions) >= MAX_SESSIONS:
            for sid in [s for s, session in self._sessions.items() if session.is_expired]:
                del self._sessions[sid]

    def register_session(self, session: SecureSession) -> None:
        """Register an externally-created session (for testing)."""
        self._sessions[session.session_id] = session
