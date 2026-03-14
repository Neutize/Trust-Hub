"""Audit log data models."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class AuditEntry(BaseModel):
    """A single entry in the hash-chained audit log."""

    model_config = ConfigDict(frozen=True)

    entry_id: str
    timestamp: datetime
    agent_did: str
    peer_did: str | None = None
    action: str
    action_hash: str
    result: Literal["success", "failure", "error", "started", "decided"]
    previous_hash: str
    entry_hash: str
    metadata: dict | None = None
