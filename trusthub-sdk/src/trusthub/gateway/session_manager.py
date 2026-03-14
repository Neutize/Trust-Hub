"""Session manager — lifecycle management for PQuAKE secure sessions."""

from __future__ import annotations

from trusthub.constants import DEFAULT_SESSION_TTL_SECONDS, SECURITY_LEVEL_TO_MLKEM, MLKEMLevel
from trusthub.transport.handshake import PQuAKEInitiator, PQuAKEResponder
from trusthub.transport.session import SecureSession


class SessionManager:
    """Manages active secure sessions between agents and the gateway.

    Wraps the PQuAKE handshake and SecureSession lifecycle with
    lookup, expiry checking, and cleanup.
    """

    def __init__(self, ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS) -> None:
        self._sessions: dict[str, SecureSession] = {}
        self._initiators: dict[str, PQuAKEInitiator] = {}
        self._responders: dict[str, PQuAKEResponder] = {}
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
        response = responder.process_init(init_msg)
        session_id = init_msg["session_id"]
        self._responders[session_id] = responder
        return response

    def process_confirm_and_finalize(
        self,
        session_id: str,
        confirm_msg: dict,
        peer_did: str,
    ) -> SecureSession:
        """Process handshake confirmation and create the secure session."""
        responder = self._responders.pop(session_id, None)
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

        # Also clean up stale handshakes (responders older than TTL)
        stale_handshakes = [
            sid for sid in self._responders
            if sid not in self._sessions
        ]
        # Simple cleanup: if responder exists but no session, remove after some time
        # For now, just clean up all stale responders
        for sid in stale_handshakes:
            if sid not in self._sessions:
                del self._responders[sid]

        return len(expired)

    def register_session(self, session: SecureSession) -> None:
        """Register an externally-created session (for testing)."""
        self._sessions[session.session_id] = session
