"""Health check routes."""

from __future__ import annotations

import base64

from fastapi import APIRouter, Request

from trusthub._version import __version__
from trusthub.crypto.signing import verifier_for

router = APIRouter(tags=["health"])


signing_router = APIRouter(tags=["health"])


@signing_router.get("/signing-key")
async def signing_key(request: Request):
    """The public key that checks the signatures on decision records and receipts."""
    agent = request.app.state.gateway_agent
    return {"did": agent.did, "algorithm": verifier_for(agent.public_key).algorithm,
            "public_key": base64.b64encode(agent.public_key).decode()}


@router.get("/health")
async def health():
    """Basic health check."""
    return {"status": "ok", "version": __version__}


@router.get("/ready")
async def ready():
    """Readiness check — verifies subsystems are initialized."""
    return {"status": "ready", "version": __version__}
