"""Console Policy Management API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from trusthub.constants import PolicyEffect
from trusthub.gateway.routes.console.models import (
    AddBindingRequest,
    AddRoleRequest,
    AddRuleRequest,
    PolicyTestRequest,
    RemoveBindingRequest,
)
from trusthub.policy.models import PolicyRule, Role, RoleBinding

router = APIRouter(prefix="/console/policy", tags=["console-policy"])


@router.get("/rules")
async def list_rules(request: Request):
    """List all policy rules."""
    store = request.app.state.policy_store
    rules = store.list_rules()
    return {"rules": [r.model_dump() for r in rules]}


@router.post("/rules")
async def add_rule(request: Request, body: AddRuleRequest):
    """Add a policy rule."""
    store = request.app.state.policy_store
    rule = PolicyRule(
        name=body.name,
        subject=body.subject,
        action=body.action,
        resource=body.resource,
        effect=PolicyEffect(body.effect),
        priority=body.priority,
    )
    store.add_rule(rule)
    _reload_engine(request)
    return {"status": "added", "rule": rule.model_dump()}


@router.delete("/rules/{name}")
async def remove_rule(request: Request, name: str):
    """Remove a policy rule by name."""
    store = request.app.state.policy_store
    store.remove_rule(name)
    _reload_engine(request)
    return {"status": "removed", "name": name}


@router.get("/roles")
async def list_roles(request: Request):
    """List all roles."""
    store = request.app.state.policy_store
    roles = store.list_roles()
    return {"roles": [r.model_dump() for r in roles.values()]}


@router.post("/roles")
async def add_role(request: Request, body: AddRoleRequest):
    """Add a role."""
    store = request.app.state.policy_store
    role = Role(name=body.name, capabilities=body.capabilities)
    store.add_role(role)
    _reload_engine(request)
    return {"status": "added", "role": role.model_dump()}


@router.delete("/roles/{name}")
async def remove_role(request: Request, name: str):
    """Remove a role."""
    store = request.app.state.policy_store
    store.remove_role(name)
    _reload_engine(request)
    return {"status": "removed", "name": name}


@router.get("/bindings")
async def list_bindings(request: Request):
    """List all role bindings."""
    store = request.app.state.policy_store
    bindings = store.list_bindings()
    return {"bindings": [b.model_dump() for b in bindings]}


@router.post("/bindings")
async def add_binding(request: Request, body: AddBindingRequest):
    """Add a role binding."""
    store = request.app.state.policy_store
    for subject in body.subjects:
        store.add_binding(body.role, subject)
    _reload_engine(request)
    binding = RoleBinding(role=body.role, subjects=body.subjects)
    return {"status": "added", "binding": binding.model_dump()}


@router.delete("/bindings")
async def remove_binding(request: Request, body: RemoveBindingRequest):
    """Remove a role binding."""
    store = request.app.state.policy_store
    for subject in body.subjects:
        store.remove_binding(body.role, subject)
    _reload_engine(request)
    return {"status": "removed"}


@router.post("/test")
async def test_policy(request: Request, body: PolicyTestRequest):
    """Test a policy evaluation (dry-run)."""
    engine = request.app.state.policy_engine
    decision = engine.evaluate(body.agent_did, body.action, body.resource)
    return {
        "effect": decision.effect.value,
        "matched_rule": decision.matched_rule,
        "reason": decision.reason,
    }


@router.get("/export")
async def export_policy(request: Request):
    """Export the current policy set as JSON."""
    store = request.app.state.policy_store
    policy_set = store.to_policy_set()
    return policy_set.model_dump()


def _reload_engine(request: Request) -> None:
    """Hot-reload the policy engine from the store."""
    store = request.app.state.policy_store
    engine = request.app.state.policy_engine
    engine.update_policy(store.to_policy_set())
