"""Skill ID data models."""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field


class SkillParameter(BaseModel):
    """A single parameter in a skill's interface."""

    model_config = ConfigDict(frozen=True)

    name: str
    type: str
    required: bool = True
    description: str = ""


class SkillDefinition(BaseModel):
    """Defines an agent tool/skill for fingerprinting.

    A skill is any callable capability exposed by an agent or platform —
    API endpoints, tool functions, MCP tools, LangChain tools, etc.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    version: str
    description: str = ""
    parameters: list[SkillParameter] = Field(default_factory=list)
    return_type: str = "any"
    provider_did: str | None = None
    source_hash: str | None = None  # hash of the implementation source if available
    metadata: dict[str, str] = Field(default_factory=dict)


class SkillFingerprint(BaseModel):
    """Content-addressable fingerprint of a skill."""

    model_config = ConfigDict(frozen=True)

    skill_id: str  # SHA3-256 tree hash
    name: str
    version: str
    provider_did: str | None = None
    registered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    verified: bool = False
    trust_score: float = Field(default=0.0, ge=0.0, le=1.0)


class SkillRegistryEntry(BaseModel):
    """A skill stored in the registry with its definition and fingerprint."""

    fingerprint: SkillFingerprint
    definition: SkillDefinition
    revoked: bool = False
    revoked_at: datetime | None = None
    revocation_reason: str | None = None
