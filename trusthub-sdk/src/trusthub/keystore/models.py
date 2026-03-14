"""Key storage data models."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class KeyMetadata(BaseModel):
    """Metadata about a stored key (no secret material)."""

    model_config = ConfigDict(frozen=True)

    did: str
    algorithm: str
    security_level: int
    fingerprint: str
    created_at: datetime
    rotated_at: datetime | None = None
    status: Literal["active", "rotated", "revoked"] = "active"
    hybrid_mode: bool = True
    entity_type: str = "agent"
