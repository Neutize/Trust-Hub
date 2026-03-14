"""PQuAKE handshake routes — establish secure sessions over HTTP."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _bytes_to_hex(obj):
    """Recursively convert bytes values to hex strings for JSON serialization."""
    if isinstance(obj, dict):
        return {k: _bytes_to_hex(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_bytes_to_hex(v) for v in obj]
    if isinstance(obj, bytes):
        return obj.hex()
    return obj


def _hex_to_bytes(obj, byte_keys=("ephemeral_kem_public_key", "kem_ciphertext", "confirm_hmac")):
    """Convert hex strings back to bytes for known binary fields."""
    if isinstance(obj, dict):
        result = {}
        for k, v in obj.items():
            if k in byte_keys and isinstance(v, str):
                result[k] = bytes.fromhex(v)
            else:
                result[k] = _hex_to_bytes(v, byte_keys)
        return result
    return obj


@router.post("/handshake/init")
async def handshake_init(request: Request, body: dict):
    """Step 1-2: Agent sends init, gateway responds.

    Body should contain the PQuAKE init message from PQuAKEInitiator.create_init().
    """
    session_mgr = request.app.state.session_manager
    gateway_agent = request.app.state.gateway_agent

    try:
        # Decode hex-encoded bytes from JSON
        decoded = _hex_to_bytes(body)
        responder = session_mgr.create_responder(
            gateway_agent.did,
            security_level=gateway_agent.security_level,
        )
        response = session_mgr.process_init(responder, decoded)
        return JSONResponse(content=_bytes_to_hex(response))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/handshake/confirm")
async def handshake_confirm(request: Request, body: dict):
    """Step 3-4: Agent sends confirmation, gateway finalizes session.

    Body should contain the PQuAKE confirm message from PQuAKEInitiator.process_response().
    """
    session_mgr = request.app.state.session_manager
    session_id = body.get("session_id")

    if not session_id:
        raise HTTPException(status_code=400, detail="Missing session_id")

    try:
        decoded = _hex_to_bytes(body)
        sender_did = decoded.get("sender_did", "")
        session = session_mgr.process_confirm_and_finalize(
            session_id, decoded, sender_did,
        )
        return {
            "status": "established",
            "session_id": session.session_id,
        }
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{session_id}")
async def get_session(request: Request, session_id: str):
    """Check session status."""
    session_mgr = request.app.state.session_manager
    session = session_mgr.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    return {
        "session_id": session.session_id,
        "local_did": session.local_did,
        "peer_did": session.peer_did,
        "is_expired": session.is_expired,
    }
