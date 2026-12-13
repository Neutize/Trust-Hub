"""Console AARTS (AI Agent Runtime Safety Standard) API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from trusthub.constants import EntityType
from trusthub.gateway.routes.console.models import (
    Globs,
    Name,
    Pattern,
    Patterns,
    Value,
    require_own_identity,
)

# Every check reads all of these, so they bound how long one check can take
MAX_POLICIES = 100
MAX_PATTERNS = 500
MAX_QUESTION_MARKS = 25

router = APIRouter(prefix="/console/aarts", tags=["console-aarts"])


class AARTSCheckRequest(BaseModel):
    identity_did: Pattern
    entity_type: EntityType
    resource: Value
    action: Name
    skill_ids: list[Pattern] = Field(default_factory=list, max_length=20)
    session_id: Name | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class AddPolicyRequest(BaseModel):
    name: Name
    description: Value = ""
    entity_types: list[EntityType] = Field(
        default_factory=lambda: [EntityType.AGENT, EntityType.HUMAN, EntityType.ORCHESTRATOR],
        min_length=1, max_length=10,
    )
    required_skill_ids: Patterns = Field(default_factory=list)
    blocked_skill_ids: Patterns = Field(default_factory=list)
    max_anomaly_score: float = Field(default=0.7, ge=0, le=1)
    allowed_resources: Globs = Field(default_factory=lambda: ["*"])
    blocked_resources: Globs = Field(default_factory=list)
    require_verified_skills: bool = False


@router.post("/check")
async def aarts_check(request: Request, body: AARTSCheckRequest):
    """Check a request through the AARTS security engine."""
    adapter = request.app.state.aarts_adapter
    if not adapter:
        raise HTTPException(status_code=503, detail="AARTS is not enabled")
    require_own_identity(request, body.identity_did)
    response = adapter.check_request(
        identity_did=body.identity_did,
        entity_type=body.entity_type,
        resource=body.resource,
        action=body.action,
        skill_ids=body.skill_ids,
        session_id=body.session_id,
        metadata=body.metadata,
    )
    return response.model_dump(mode="json")


@router.get("/policies")
async def list_policies(request: Request):
    """List all AARTS runtime safety policies."""
    engine = request.app.state.security_engine
    if not engine:
        raise HTTPException(status_code=503, detail="AARTS is not enabled")
    policies = engine.get_policies()
    return {
        "policies": [p.model_dump(mode="json") for p in policies],
        "total": len(policies),
    }


@router.post("/policies")
async def add_policy(request: Request, body: AddPolicyRequest):
    """Add a new AARTS runtime safety policy."""
    from trusthub.aarts.models import AARTSPolicy

    engine = request.app.state.security_engine
    if not engine:
        raise HTTPException(status_code=503, detail="AARTS is not enabled")
    if len(engine.get_policies()) >= MAX_POLICIES:
        raise HTTPException(status_code=409, detail=f"At most {MAX_POLICIES} policies")
    texts = [
        text for p in (*engine.get_policies(), body)
        for text in (*p.allowed_resources, *p.blocked_resources, *p.required_skill_ids,
                     *p.blocked_skill_ids)
        if text != "*"
    ]
    if len(texts) > MAX_PATTERNS:
        raise HTTPException(
            status_code=409, detail=f"At most {MAX_PATTERNS} resources and skills in all policies"
        )
    if sum("?" in text for text in texts) > MAX_QUESTION_MARKS:
        raise HTTPException(
            status_code=409, detail=f"At most {MAX_QUESTION_MARKS} patterns with ?. Use * instead"
        )
    policy = AARTSPolicy(
        name=body.name,
        description=body.description,
        entity_types=body.entity_types,
        required_skill_ids=body.required_skill_ids,
        blocked_skill_ids=body.blocked_skill_ids,
        max_anomaly_score=body.max_anomaly_score,
        allowed_resources=body.allowed_resources,
        blocked_resources=body.blocked_resources,
        require_verified_skills=body.require_verified_skills,
    )
    engine.add_policy(policy)
    return {"status": "created", "policy_id": policy.policy_id, "name": policy.name}


@router.delete("/policies/{policy_id}")
async def remove_policy(request: Request, policy_id: str):
    """Remove an AARTS policy."""
    engine = request.app.state.security_engine
    if not engine:
        raise HTTPException(status_code=503, detail="AARTS is not enabled")
    removed = engine.remove_policy(policy_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Policy not found")
    return {"status": "removed", "policy_id": policy_id}
