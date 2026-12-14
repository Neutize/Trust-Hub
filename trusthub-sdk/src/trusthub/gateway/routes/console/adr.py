"""Console ADR (Agent Detection & Response) API routes."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from trusthub.adr.models import BehaviorEvent
from trusthub.constants import BehaviorEventType, EntityType
from trusthub.exceptions import AgentQuarantinedError
from trusthub.gateway.routes.console.models import Identity, note, require_own_identity

router = APIRouter(prefix="/console/adr", tags=["console-adr"])


@router.get("/stats")
async def adr_stats(request: Request):
    """Get ADR statistics."""
    monitor = request.app.state.behavior_monitor
    if not monitor:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    return {
        **monitor.get_stats(),
        "unresolved_incidents": request.app.state.incident_responder.count_unresolved(),
    }


class ReportedEvent(BaseModel):
    """One thing an identity did. The gateway sets the time itself."""

    identity_did: Identity
    entity_type: EntityType = EntityType.AGENT
    event_type: BehaviorEventType
    resource: str = Field(default="", max_length=512)
    action: str = Field(default="", max_length=128)
    metadata: dict[str, str | int | float | bool] = Field(default_factory=dict, max_length=20)
    ip_address: str | None = Field(default=None, max_length=64)
    user_agent: str | None = Field(default=None, max_length=256)

    @field_validator("metadata")
    @classmethod
    def _short_values(cls, value: dict) -> dict:
        if any(len(k) > 64 or len(str(v)) > 256 for k, v in value.items()):
            raise ValueError("metadata keys may have 64 characters and values 256")
        return value

    def to_event(self) -> BehaviorEvent:
        # The detector compares text, and JSON true/false must read "true"/"false"
        details = {
            k: str(v).lower() if isinstance(v, bool) else str(v)
            for k, v in self.metadata.items()
            # Set only by the gateway's own runtime checks
            if k not in ("refused_by", "decision", "source")
        }
        details["source"] = "reported"
        if self.action:
            details["action"] = self.action
        return BehaviorEvent(
            identity_did=self.identity_did,
            entity_type=self.entity_type,
            event_type=self.event_type,
            resource=self.resource,
            details=details,
            ip_address=self.ip_address,
            user_agent=self.user_agent,
        )


class ReportedEvents(BaseModel):
    events: list[ReportedEvent] = Field(min_length=1, max_length=100)


@router.post("/events")
async def record_events(request: Request, body: ReportedEvents | ReportedEvent):
    """Record what an agent or person did and check it for threats.

    Send one event, or up to 100 as ``{"events": [...]}``. Each event counts as one
    request toward the plan's daily limit.
    """
    responder = request.app.state.incident_responder
    if not responder:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    events = body.events if isinstance(body, ReportedEvents) else [body]
    for event in events:
        require_own_identity(request, event.identity_did)

    principal = getattr(request.state, "principal", None)
    if principal is not None and len(events) > 1:
        # The sign-in layer has already counted the call itself as one request
        request.app.state.usage_meter.record_request(
            principal.key_id, principal.org_id, count=len(events) - 1
        )

    results = []
    for reported in events:
        result = {"identity_did": reported.identity_did, "recorded": True, "quarantined": False}
        try:
            incident = responder.observe(reported.to_event())
        except AgentQuarantinedError:
            result.update(recorded=False, quarantined=True)
        else:
            if incident is not None:
                result["incident"] = incident.model_dump(mode="json")
                result["quarantined"] = responder.monitor.is_quarantined(reported.identity_did)
        results.append(result)
    return {
        "results": results,
        "recorded": sum(r["recorded"] for r in results),
        "threats": sum("incident" in r for r in results),
    }


@router.get("/profiles")
async def list_profiles(request: Request, limit: int = 50):
    """List monitored identities, most recently active first."""
    monitor = request.app.state.behavior_monitor
    if not monitor:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    profiles = monitor.list_identities(limit=max(1, min(limit, 500)))
    return {"profiles": profiles, "total": len(profiles)}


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
    identity_did: Identity
    reason: str = Field(max_length=1024)


@router.post("/quarantine")
async def quarantine_identity(request: Request, body: QuarantineRequest):
    """Manually quarantine an identity."""
    monitor = request.app.state.behavior_monitor
    if not monitor:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    monitor.quarantine(body.identity_did, body.reason)
    note(request, "agent stopped", agent=body.identity_did, reason=body.reason)
    return {"status": "quarantined", "identity_did": body.identity_did}


@router.delete("/quarantine/{identity_did:path}")
async def unquarantine_identity(request: Request, identity_did: str, was_attack: bool = False):
    """Let an identity act again. After an attack, its usual work is learned anew."""
    responder = request.app.state.incident_responder
    if not responder:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    responder.release(identity_did, was_attack)
    note(request, "agent released", agent=identity_did, was_attack=was_attack)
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
    notes: str = Field(default="", max_length=4096)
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
    note(request, "incident resolved", agent=result.alert.identity_did, incident=incident_id,
         released=body.unquarantine)
    return result.model_dump(mode="json")


class SlowMisuseRequest(BaseModel):
    mode: Literal["off", "warn", "stop"]


@router.get("/slow-misuse")
async def slow_misuse(request: Request):
    """What happens when an agent quietly leaves its usual work, and how many it has learned."""
    responder = request.app.state.incident_responder
    if not responder:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    return responder.slow.status()


@router.put("/slow-misuse")
async def set_slow_misuse(request: Request, body: SlowMisuseRequest):
    """Choose between "off", "warn" and "stop"."""
    responder = request.app.state.incident_responder
    if not responder:
        raise HTTPException(status_code=503, detail="ADR is not enabled")
    responder.slow.mode = body.mode
    note(request, "slow misuse setting", mode=body.mode)
    return responder.slow.status()
