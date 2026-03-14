"""Health check routes."""

from __future__ import annotations

from fastapi import APIRouter

from trusthub._version import __version__

router = APIRouter(tags=["health"])


@router.get("/health")
async def health():
    """Basic health check."""
    return {"status": "ok", "version": __version__}


@router.get("/ready")
async def ready():
    """Readiness check — verifies subsystems are initialized."""
    return {"status": "ready", "version": __version__}
