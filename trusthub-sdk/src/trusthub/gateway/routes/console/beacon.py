"""Console Beacon (Threat Intelligence Sharing) API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/console/beacon", tags=["console-beacon"])


@router.get("/stats")
async def beacon_stats(request: Request):
    """Get beacon statistics."""
    store = request.app.state.beacon_store
    if not store:
        raise HTTPException(status_code=503, detail="Beacon is not enabled")
    return store.get_stats()


@router.get("/alerts")
async def list_beacons(
    request: Request,
    alert_type: str | None = None,
    severity: str | None = None,
    source_org: str | None = None,
    limit: int = 50,
):
    """List threat intelligence beacons."""
    store = request.app.state.beacon_store
    if not store:
        raise HTTPException(status_code=503, detail="Beacon is not enabled")

    from trusthub.constants import BeaconAlertType, ThreatSeverity

    at = BeaconAlertType(alert_type) if alert_type else None
    sev = ThreatSeverity(severity) if severity else None
    beacons = store.get_beacons(
        alert_type=at, severity=sev, source_org=source_org, limit=limit,
    )
    return {
        "beacons": [b.model_dump(mode="json") for b in beacons],
        "total": len(beacons),
    }


@router.get("/alerts/{beacon_id}")
async def get_beacon(request: Request, beacon_id: str):
    """Get a specific beacon by ID."""
    store = request.app.state.beacon_store
    if not store:
        raise HTTPException(status_code=503, detail="Beacon is not enabled")
    beacon = store.get_beacon(beacon_id)
    if not beacon:
        raise HTTPException(status_code=404, detail="Beacon not found")
    return beacon.model_dump(mode="json")


@router.post("/alerts")
async def publish_beacon(request: Request):
    """Publish a new threat intelligence beacon."""
    store = request.app.state.beacon_store
    if not store:
        raise HTTPException(status_code=503, detail="Beacon is not enabled")

    body = await request.json()
    from trusthub.beacon.models import ThreatBeacon
    from trusthub.constants import BeaconAlertType, ThreatSeverity

    beacon = ThreatBeacon(
        alert_type=BeaconAlertType(body.get("alert_type", "active_threat")),
        severity=ThreatSeverity(body.get("severity", "medium")),
        title=body.get("title", ""),
        description=body.get("description", ""),
        source_org=body.get("source_org", "default"),
        source_did=body.get("source_did", f"did:trusthub:{body.get('source_org', 'default')}:console"),
        subject_did=body.get("subject_did"),
        subject_skill_id=body.get("subject_skill_id"),
        indicators=body.get("indicators", []),
        federation_ids=body.get("federation_ids", []),
    )
    store.store_beacon(beacon)
    return beacon.model_dump(mode="json")


@router.get("/subject/{subject_did:path}")
async def beacons_by_subject(request: Request, subject_did: str):
    """Get all beacons related to a specific identity."""
    store = request.app.state.beacon_store
    if not store:
        raise HTTPException(status_code=503, detail="Beacon is not enabled")
    beacons = store.get_by_subject(subject_did)
    return {
        "beacons": [b.model_dump(mode="json") for b in beacons],
        "total": len(beacons),
    }
