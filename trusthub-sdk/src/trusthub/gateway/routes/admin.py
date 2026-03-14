"""Admin routes — session management and audit query."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/sessions")
async def list_sessions(request: Request):
    """List all active sessions."""
    session_mgr = request.app.state.session_manager
    return {"sessions": session_mgr.list_sessions(), "count": session_mgr.active_count}


@router.delete("/sessions/{session_id}")
async def delete_session(request: Request, session_id: str):
    """Terminate an active session."""
    session_mgr = request.app.state.session_manager
    if session_mgr.close_session(session_id):
        return {"status": "closed", "session_id": session_id}
    raise HTTPException(status_code=404, detail="Session not found")


@router.get("/audit")
async def query_audit(
    request: Request,
    agent_did: str | None = None,
    action: str | None = None,
    limit: int = 50,
):
    """Query the gateway audit log."""
    audit = request.app.state.audit_logger
    entries = audit.query(agent_did=agent_did, action=action, limit=limit)
    return {
        "entries": [e.model_dump(mode="json") for e in entries],
        "count": len(entries),
    }


@router.get("/services")
async def list_services(request: Request):
    """List registered upstream services."""
    proxy_client = request.app.state.proxy_client
    return {"services": proxy_client.list_services()}


@router.post("/sessions/cleanup")
async def cleanup_sessions(request: Request):
    """Remove expired sessions."""
    session_mgr = request.app.state.session_manager
    removed = session_mgr.cleanup_expired()
    return {"removed": removed, "active": session_mgr.active_count}
