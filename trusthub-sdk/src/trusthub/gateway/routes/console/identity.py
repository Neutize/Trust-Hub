"""Console Identity Management API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from trusthub.agent.trust_agent import TrustAgent
from trusthub.gateway.routes.console.models import CreateDIDRequest

router = APIRouter(prefix="/console/identity", tags=["console-identity"])


@router.get("/dids")
async def list_dids(
    request: Request,
    org: str | None = None,
    entity_type: str | None = None,
    limit: int = 100,
):
    """List registered DIDs with optional filters."""
    registry = request.app.state.did_registry
    did_strings = registry.list_dids(org=org, entity_type=entity_type)

    results = []
    for did_str in did_strings[:limit]:
        try:
            doc = registry.get(did_str)
            meta = doc.trust_hub
            results.append({
                "did": did_str,
                "entity_type": meta.entity_type if meta else None,
                "security_level": meta.security_level if meta else None,
                "capabilities": meta.capabilities if meta else [],
            })
        except Exception:
            results.append({"did": did_str})

    return {"dids": results, "total": len(results)}


@router.get("/dids/{did:path}")
async def get_did(request: Request, did: str):
    """Get a DID document."""
    resolver = request.app.state.resolver
    try:
        doc = resolver.resolve(did)
        return doc.model_dump(by_alias=True, mode="json")
    except Exception:
        raise HTTPException(status_code=404, detail=f"DID not found: {did}")


@router.post("/dids")
async def create_did(request: Request, body: CreateDIDRequest):
    """Create a new DID with PQC identity."""
    resolver = request.app.state.resolver
    registry = request.app.state.did_registry
    try:
        agent = TrustAgent.create(
            org=body.org,
            entity_type=body.entity_type,
            capabilities=body.capabilities,
            security_level=body.security_level,
            resolver=resolver,
            audit_path=request.app.state.config.audit_path,
        )
        registry.store(agent.did_document)
        return {
            "did": agent.did,
            "entity_type": body.entity_type,
            "security_level": body.security_level,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/dids/{did:path}/deactivate")
async def deactivate_did(request: Request, did: str):
    """Deactivate a DID."""
    registry = request.app.state.did_registry
    try:
        registry.deactivate(did)
        if request.app.state.resolver.is_registered(did):
            request.app.state.resolver.deactivate(did)
        return {"status": "deactivated", "did": did}
    except Exception:
        raise HTTPException(status_code=404, detail=f"DID not found: {did}")


@router.get("/stats")
async def identity_stats(request: Request):
    """Get identity statistics."""
    registry = request.app.state.did_registry
    all_dids = registry.list_dids()
    by_org: dict[str, int] = {}

    for did_str in all_dids:
        parts = did_str.split(":")
        org = parts[2] if len(parts) > 2 else "unknown"
        by_org[org] = by_org.get(org, 0) + 1

    return {
        "total": len(all_dids),
        "by_org": by_org,
    }
