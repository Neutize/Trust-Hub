"""Policy data models — roles, rules, policy sets, and decisions."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from trusthub.constants import PolicyEffect


class Role(BaseModel):
    """A named role with a list of allowed capability patterns."""

    model_config = ConfigDict(frozen=True)

    name: str
    capabilities: list[str] = Field(default_factory=list)


class PolicyRule(BaseModel):
    """A single access control rule.

    Subject patterns match against:
      - Exact DID: "did:trusthub:acme:abc123"
      - DID glob: "did:trusthub:acme:*"
      - Role: "role:operator"
      - Entity type: "entity:agent"

    Action and resource patterns support glob wildcards (* matches anything).
    """

    model_config = ConfigDict(frozen=True)

    name: str
    subject: str
    action: str = "*"
    resource: str = "*"
    effect: PolicyEffect = PolicyEffect.ALLOW
    priority: int = 100
    approvals: int = Field(default=1, ge=1, le=2)  # people needed, if effect is ASK


class RoleBinding(BaseModel):
    """Binds a role to a set of subject patterns."""

    model_config = ConfigDict(frozen=True)

    role: str
    subjects: list[str] = Field(default_factory=list)


class PolicySet(BaseModel):
    """A complete policy configuration."""

    version: str = "1.0"
    default_effect: PolicyEffect = PolicyEffect.DENY
    roles: dict[str, Role] = Field(default_factory=dict)
    bindings: list[RoleBinding] = Field(default_factory=list)
    rules: list[PolicyRule] = Field(default_factory=list)


class PolicyDecision(BaseModel):
    """Result of a policy evaluation."""

    model_config = ConfigDict(frozen=True)

    effect: PolicyEffect
    matched_rule: PolicyRule | None = None
    reason: str = ""
