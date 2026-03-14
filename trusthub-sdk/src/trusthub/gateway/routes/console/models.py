"""Request/response models for the console API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CreateDIDRequest(BaseModel):
    """Request to create a new DID."""
    org: str
    entity_type: str = "agent"
    capabilities: list[str] = Field(default_factory=list)
    security_level: int = 3


class PolicyTestRequest(BaseModel):
    """Request to test a policy evaluation."""
    agent_did: str
    action: str = "*"
    resource: str = "*"


class AddRuleRequest(BaseModel):
    """Request to add a policy rule."""
    name: str
    subject: str
    action: str = "*"
    resource: str = "*"
    effect: str = "allow"
    priority: int = 100


class AddRoleRequest(BaseModel):
    """Request to add a role."""
    name: str
    capabilities: list[str] = Field(default_factory=list)


class AddBindingRequest(BaseModel):
    """Request to add a role binding."""
    role: str
    subjects: list[str]


class RemoveBindingRequest(BaseModel):
    """Request to remove a role binding."""
    role: str
    subjects: list[str]


class FederationConfigRequest(BaseModel):
    """Request to configure federation."""
    trusted_orgs: list[str] = Field(default_factory=list)
    trust_mode: str = "direct"
