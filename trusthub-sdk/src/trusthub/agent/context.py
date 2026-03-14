"""Per-request security context for TrustAgent actions."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field


class TrustContext(BaseModel):
    """Security context attached to each agent action."""

    model_config = ConfigDict(frozen=True)

    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_did: str
    peer_did: str | None = None
    session_id: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    security_level: int = 3
    action: str = ""
    delegation_chain: list[str] = Field(default_factory=list)
