"""Gateway request/response models."""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field


class GatewayRequest(BaseModel):
    """Incoming request to the gateway proxy."""

    agent_did: str = Field(min_length=1, max_length=256)
    signature: str
    algorithm: str
    fingerprint: str
    target_service: str
    target_path: str = ""
    method: str = "POST"
    headers: dict[str, str] = Field(default_factory=dict)
    body: str | None = None
    session_id: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class GatewayResponse(BaseModel):
    """Response envelope from the gateway."""

    request_id: str
    status: str
    status_code: int = 200
    data: dict | str | None = None
    audit_entry_id: str | None = None
    gateway_did: str | None = None
    gateway_signature: str | None = None


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str
    detail: str = ""
    request_id: str | None = None
