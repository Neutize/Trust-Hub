"""Console ADR (Agent Detection & Response) API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

router = APIRouter(prefix="/console/adr", tags=["console-adr"])


@router.get("/stats")
async def adr_stats(request: Request):
    """Get ADR statistics."""
    monitor = request.app.state.behavior_monitor
    if not monitor:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    return monitor.get_stats()


@router.get("/alerts")
async def list_alerts(
    request: Request,
    identity_did: str | None = None,
    limit: int = 50,
):
    """List threat alerts with optional identity filter."""
    monitor = request.app.state.behavior_monitor
    if not monitor:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    alerts = monitor.get_alerts(identity_did=identity_did, limit=limit)
    return {
        "alerts": [a.model_dump(mode="json") for a in alerts],
        "total": len(alerts),
    }


@router.get("/profile/{identity_did:path}")
async def get_profile(request: Request, identity_did: str):
    """Get behavioral profile for an identity."""
    monitor = request.app.state.behavior_monitor
    if not monitor:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    profile = monitor.get_profile(identity_did)
    if not profile:
        raise HTTPException(status_code=404, detail="No profile found")
    return profile.model_dump(mode="json")


@router.get("/quarantine")
async def list_quarantined(request: Request):
    """List quarantined identities."""
    monitor = request.app.state.behavior_monitor
    if not monitor:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    rows = monitor._conn.execute(
        "SELECT * FROM quarantined_identities ORDER BY quarantined_at DESC"
    ).fetchall()
    return {
        "quarantined": [dict(r) for r in rows],
        "total": len(rows),
    }


class QuarantineRequest(BaseModel):
    identity_did: str
    reason: str


@router.post("/quarantine")
async def quarantine_identity(request: Request, body: QuarantineRequest):
    """Manually quarantine an identity."""
    monitor = request.app.state.behavior_monitor
    if not monitor:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    monitor.quarantine(body.identity_did, body.reason)
    return {"status": "quarantined", "identity_did": body.identity_did}


@router.delete("/quarantine/{identity_did:path}")
async def unquarantine_identity(request: Request, identity_did: str):
    """Remove an identity from quarantine."""
    monitor = request.app.state.behavior_monitor
    if not monitor:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    monitor.unquarantine(identity_did)
    return {"status": "unquarantined", "identity_did": identity_did}


@router.get("/incidents")
async def list_incidents(
    request: Request,
    identity_did: str | None = None,
    limit: int = 50,
):
    """List incident records."""
    responder = request.app.state.incident_responder
    if not responder:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    incidents = responder.get_incidents(identity_did=identity_did, limit=limit)
    return {
        "incidents": [i.model_dump(mode="json") for i in incidents],
        "total": len(incidents),
    }


class ResolveIncidentRequest(BaseModel):
    notes: str = ""
    unquarantine: bool = False


@router.post("/incidents/{incident_id}/resolve")
async def resolve_incident(
    request: Request,
    incident_id: str,
    body: ResolveIncidentRequest,
):
    """Resolve an incident."""
    responder = request.app.state.incident_responder
    if not responder:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    result = responder.resolve_incident(
        incident_id, notes=body.notes, unquarantine=body.unquarantine,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Incident not found")
    return result.model_dump(mode="json")
