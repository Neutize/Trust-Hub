"""Gateway configuration model."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from trusthub.constants import (
    DEFAULT_GATEWAY_HOST,
    DEFAULT_GATEWAY_PORT,
    DEFAULT_RATE_LIMIT_RPM,
    DEFAULT_SECURITY_LEVEL,
    DEFAULT_SESSION_TTL_SECONDS,
)


class ServiceRegistration(BaseModel):
    """An upstream tool or service the gateway can proxy to."""

    name: str
    url: str
    required_capabilities: list[str] = Field(default_factory=list)
    description: str = ""
    # Headers from the agent to pass on, besides the usual content and tracing ones
    forward_headers: list[str] = Field(default_factory=list)


class GatewayConfig(BaseModel):
    """Configuration for a Trust Hub Gateway instance."""

    host: str = DEFAULT_GATEWAY_HOST
    port: int = DEFAULT_GATEWAY_PORT
    policy_path: Path | None = None
    audit_path: Path | None = None
    upstream_services: dict[str, ServiceRegistration] = Field(default_factory=dict)
    session_ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS
    rate_limit_rpm: int = DEFAULT_RATE_LIMIT_RPM
    require_encryption: bool = False
    security_level: int = DEFAULT_SECURITY_LEVEL
    gateway_org: str = "trusthub-gateway"
    registry_path: Path | None = None
    ledger_path: Path | None = None
    policy_db_path: Path | None = None
    adr_path: Path | None = None
    skill_registry_path: Path | None = None
    beacon_path: Path | None = None
    # Federation and RWA settings. Without a file they last until the gateway stops.
    console_path: Path | None = None
    # Decision record and approvals. Without files they last until the gateway stops
    decisions_path: Path | None = None
    approvals_path: Path | None = None
    # Keeps the gateway's own identity, and so its signatures, the same after a restart
    identity_path: Path | None = None
    identity_passphrase: str = Field(default="", repr=False)
    adr_enabled: bool = True
    aarts_enabled: bool = True
    beacon_enabled: bool = True
    billing_path: Path | None = None
    usage_path: Path | None = None
