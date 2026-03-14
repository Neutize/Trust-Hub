"""Federation data models for cross-organization trust."""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field


class FederationConfig(BaseModel):
    """Configuration for a federated trust relationship between organizations."""

    model_config = ConfigDict(frozen=True)

    org_id: str
    remote_org_id: str
    trust_level: float = Field(default=0.5, ge=0.0, le=1.0)
    allowed_capabilities: list[str] = Field(default_factory=lambda: ["*"])
    max_delegation_depth: int = 2
    established_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None
    bidirectional: bool = True


class CrossOrgTrustRecord(BaseModel):
    """Records a trust relationship between entities in different organizations."""

    model_config = ConfigDict(frozen=True)

    record_id: str
    source_org: str
    target_org: str
    source_did: str
    target_did: str
    trust_type: str  # "federation", "credential_exchange", "delegation"
    trust_score: float = Field(ge=0.0, le=1.0)
    evidence: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class FederationAgreement(BaseModel):
    """A mutual trust agreement between two organizations."""

    model_config = ConfigDict(frozen=True)

    agreement_id: str
    org_a: str
    org_b: str
    configs: list[FederationConfig] = Field(default_factory=list)
    status: str = "active"  # active, suspended, revoked
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
