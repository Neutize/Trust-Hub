"""Secure MCP transport — encrypted communication for agent-tool interactions.

Provides a quantum-resistant transport layer that wraps standard MCP
communication with ML-KEM key exchange and AES-256-GCM encryption.
"""

from __future__ import annotations

import json

from trusthub.transport.handshake import PQuAKEInitiator, PQuAKEResponder
from trusthub.transport.session import SecureSession


def perform_local_handshake(
    initiator_did: str,
    responder_did: str,
    security_level: int = 3,
) -> tuple[SecureSession, SecureSession]:
    """Perform a complete PQuAKE handshake between two local agents.

    This is a convenience function for testing and local multi-agent setups.

    Returns:
        Tuple of (initiator_session, responder_session).
    """
    initiator = PQuAKEInitiator(initiator_did, security_level)
    responder = PQuAKEResponder(responder_did, security_level)

    # Step 1: Initiator creates init message
    init_msg = initiator.create_init()

    # Step 2: Responder processes init, creates response
    response_msg = responder.process_init(init_msg)

    # Step 3: Initiator processes response, creates confirmation
    confirm_msg = initiator.process_response(response_msg, responder_did)

    # Step 4: Responder processes confirmation, creates completion
    complete_msg = responder.process_confirm(confirm_msg)

    # Both sides finalize
    initiator_session = initiator.finalize(complete_msg)
    responder_session = responder.finalize()

    return initiator_session, responder_session
