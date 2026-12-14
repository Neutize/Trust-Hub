"""Secure MCP transport — encrypted communication for agent-tool interactions.

Provides a quantum-resistant transport layer that wraps standard MCP
communication with ML-KEM key exchange and AES-256-GCM encryption.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from trusthub.transport.handshake import PQuAKEInitiator, PQuAKEResponder
from trusthub.transport.session import SecureSession

if TYPE_CHECKING:
    from trusthub.agent.trust_agent import TrustAgent
    from trusthub.identity.resolver import DIDResolver


def perform_local_handshake(
    initiator_did: str | TrustAgent,
    responder_did: str | TrustAgent,
    security_level: int = 3,
    resolver: DIDResolver | None = None,
) -> tuple[SecureSession, SecureSession]:
    """Perform a complete PQuAKE handshake between two local agents.

    This is a convenience function for testing and local multi-agent setups. Give two
    TrustAgents and the resolver that knows them, and each proves its identity to the other.

    Returns:
        Tuple of (initiator_session, responder_session).
    """
    def side(kind, who):
        if isinstance(who, str):
            return kind(who, security_level)
        return kind(who.did, security_level, identity=who, resolver=resolver)

    initiator = side(PQuAKEInitiator, initiator_did)
    responder = side(PQuAKEResponder, responder_did)

    # Step 1: Initiator creates init message
    init_msg = initiator.create_init()

    # Step 2: Responder processes init, creates response
    response_msg = responder.process_init(init_msg)

    # Step 3: Initiator processes response, creates confirmation
    confirm_msg = initiator.process_response(response_msg, response_msg["sender_did"])

    # Step 4: Responder processes confirmation, creates completion
    complete_msg = responder.process_confirm(confirm_msg)

    # Both sides finalize
    initiator_session = initiator.finalize(complete_msg)
    responder_session = responder.finalize()

    return initiator_session, responder_session
