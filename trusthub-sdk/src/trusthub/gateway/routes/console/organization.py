"""Console Organization Management API routes."""

from __future__ import annotations

from fastapi import APIRouter, Request

from trusthub.gateway.routes.console.models import FederationConfigRequest

router = APIRouter(prefix="/console/org", tags=["console-org"])


@router.get("")
async def list_organizations(request: Request):
    """List organizations (derived from DID prefixes)."""
    registry = request.app.state.did_registry
    all_dids = registry.list_dids()
    orgs: dict[str, int] = {}
    for did_str in all_dids:
        parts = did_str.split(":")
        org = parts[2] if len(parts) > 2 else "unknown"
        orgs[org] = orgs.get(org, 0) + 1
    return {
        "organizations": [
            {"org_id": org, "did_count": count}
            for org, count in sorted(orgs.items())
        ]
    }


@router.get("/{org_id}/dids")
async def list_org_dids(request: Request, org_id: str, limit: int = 100):
    """List DIDs for a specific organization."""
    registry = request.app.state.did_registry
    did_strings = registry.list_dids(org=org_id)
    results = []
    for did_str in did_strings[:limit]:
        results.append({"did": did_str})
    return {"org_id": org_id, "dids": results, "total": len(results)}


@router.get("/{org_id}/stats")
async def org_stats(request: Request, org_id: str):
    """Get organization-level statistics."""
    registry = request.app.state.did_registry
    did_strings = registry.list_dids(org=org_id)

    store = request.app.state.ledger_store
    from trusthub.constants import LedgerEntryType
    cred_count = 0
    deleg_count = 0
    for did_str in did_strings:
        cred_count += len(store.query(subject_did=did_str, entry_type=LedgerEntryType.CREDENTIAL))
        deleg_count += len(store.query(subject_did=did_str, entry_type=LedgerEntryType.DELEGATION))

    return {
        "org_id": org_id,
        "total_dids": len(did_strings),
        "credential_count": cred_count,
        "delegation_count": deleg_count,
    }


@router.get("/{org_id}/federation")
async def get_federation_config(request: Request, org_id: str):
    """Get federation configuration for an organization."""
    config = getattr(request.app.state, "federation_configs", {})
    org_config = config.get(org_id)
    if org_config is None:
        return {
            "org_id": org_id,
            "trusted_orgs": [],
            "trust_mode": "direct",
            "status": "not_configured",
        }
    return org_config


@router.put("/{org_id}/federation")
async def set_federation_config(request: Request, org_id: str, body: FederationConfigRequest):
    """Set federation configuration for an organization."""
    if not hasattr(request.app.state, "federation_configs"):
        request.app.state.federation_configs = {}
    request.app.state.federation_configs[org_id] = {
        "org_id": org_id,
        "trusted_orgs": body.trusted_orgs,
        "trust_mode": body.trust_mode,
        "status": "active",
    }
    return {
        "status": "updated",
        "org_id": org_id,
        "trusted_orgs": body.trusted_orgs,
        "trust_mode": body.trust_mode,
    }
