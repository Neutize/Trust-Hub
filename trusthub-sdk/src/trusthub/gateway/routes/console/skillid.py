"""Console Skill ID API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/console/skillid", tags=["console-skillid"])


class RegisterSkillRequest(BaseModel):
    name: str
    version: str
    description: str = ""
    parameters: list[dict] = Field(default_factory=list)
    return_type: str = "any"
    provider_did: str | None = None
    source_hash: str | None = None


class RevokeSkillRequest(BaseModel):
    reason: str


@router.get("/skills")
async def list_skills(request: Request, include_revoked: bool = False):
    """List all registered skills."""
    registry = request.app.state.skill_registry
    entries = registry.list_all(include_revoked=include_revoked)
    return {
        "skills": [
            {
                "skill_id": e.fingerprint.skill_id,
                "name": e.fingerprint.name,
                "version": e.fingerprint.version,
                "provider_did": e.fingerprint.provider_did,
                "registered_at": e.fingerprint.registered_at.isoformat(),
                "verified": e.fingerprint.verified,
                "trust_score": e.fingerprint.trust_score,
                "revoked": e.revoked,
            }
            for e in entries
        ],
        "total": len(entries),
    }


@router.post("/skills")
async def register_skill(request: Request, body: RegisterSkillRequest):
    """Register a new skill."""
    from trusthub.skillid.models import SkillDefinition, SkillParameter

    params = [SkillParameter(**p) for p in body.parameters]
    definition = SkillDefinition(
        name=body.name,
        version=body.version,
        description=body.description,
        parameters=params,
        return_type=body.return_type,
        provider_did=body.provider_did,
        source_hash=body.source_hash,
    )
    registry = request.app.state.skill_registry
    fp = registry.register(definition)
    return {
        "skill_id": fp.skill_id,
        "name": fp.name,
        "version": fp.version,
        "registered_at": fp.registered_at.isoformat(),
    }


@router.get("/skills/by-name/{name}")
async def lookup_by_name(request: Request, name: str):
    """Look up skills by name (for slopsquatting detection)."""
    registry = request.app.state.skill_registry
    entries = registry.lookup_by_name(name)
    return {
        "skills": [
            {
                "skill_id": e.fingerprint.skill_id,
                "name": e.fingerprint.name,
                "version": e.fingerprint.version,
                "revoked": e.revoked,
            }
            for e in entries
        ],
        "total": len(entries),
    }


@router.get("/skills/{skill_id}")
async def get_skill(request: Request, skill_id: str):
    """Get a skill by ID."""
    registry = request.app.state.skill_registry
    try:
        entry = registry.lookup(skill_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {
        "fingerprint": {
            "skill_id": entry.fingerprint.skill_id,
            "name": entry.fingerprint.name,
            "version": entry.fingerprint.version,
            "provider_did": entry.fingerprint.provider_did,
            "registered_at": entry.fingerprint.registered_at.isoformat(),
            "verified": entry.fingerprint.verified,
            "trust_score": entry.fingerprint.trust_score,
        },
        "definition": entry.definition.model_dump(mode="json"),
        "revoked": entry.revoked,
    }


@router.post("/skills/{skill_id}/revoke")
async def revoke_skill(request: Request, skill_id: str, body: RevokeSkillRequest):
    """Revoke a skill registration."""
    registry = request.app.state.skill_registry
    try:
        registry.revoke(skill_id, body.reason)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"status": "revoked", "skill_id": skill_id}


@router.post("/skills/verify")
async def verify_skill(request: Request, body: RegisterSkillRequest):
    """Verify a skill against the registry."""
    from trusthub.exceptions import SkillNotFoundError, SkillTamperingError
    from trusthub.skillid.models import SkillDefinition, SkillParameter

    params = [SkillParameter(**p) for p in body.parameters]
    definition = SkillDefinition(
        name=body.name,
        version=body.version,
        description=body.description,
        parameters=params,
        return_type=body.return_type,
        provider_did=body.provider_did,
        source_hash=body.source_hash,
    )
    registry = request.app.state.skill_registry
    try:
        fp = registry.verify_skill(definition)
        return {"verified": True, "skill_id": fp.skill_id}
    except (SkillNotFoundError, SkillTamperingError) as e:
        return {"verified": False, "error": str(e)}
