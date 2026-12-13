"""ADR data models — behavioral events, profiles, threats, and incidents."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field

from trusthub.constants import (
    BehaviorEventType,
    EntityType,
    ResponseAction,
    ThreatSeverity,
    ThreatType,
)


class BehaviorEvent(BaseModel):
    """A single behavioral event observed for an identity (human or agent)."""

    model_config = ConfigDict(frozen=True)

    event_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    identity_did: str
    entity_type: EntityType
    event_type: BehaviorEventType
    resource: str = ""  # what was accessed/invoked
    details: dict[str, str] = Field(default_factory=dict)
    ip_address: str | None = None
    user_agent: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BehaviorBaseline(BaseModel):
    """Statistical baseline of normal behavior for an identity."""

    avg_events_per_window: float = 0.0
    std_events_per_window: float = 0.0
    common_event_types: dict[str, float] = Field(default_factory=dict)  # type -> frequency
    common_resources: dict[str, float] = Field(default_factory=dict)
    common_actions: dict[str, float] = Field(default_factory=dict)
    resource_variety: float = 0.0  # distinct resources / events; near 1 = always new
    typical_hours: list[int] = Field(default_factory=list)  # UTC hours
    observed_windows: int = 0  # windows with at least one event
    observed_days: int = 0
    sample_count: int = 0
    is_ready: bool = False  # enough history to judge new events


class BehaviorProfile(BaseModel):
    """Behavioral profile for any identity — human or agent.

    Tracks patterns and baselines to detect anomalies regardless
    of whether the identity holder is human or AI.
    """

    identity_did: str
    entity_type: EntityType
    baseline: BehaviorBaseline = Field(default_factory=BehaviorBaseline)
    recent_events: list[BehaviorEvent] = Field(default_factory=list)
    anomaly_score: float = Field(default=0.0, ge=0.0, le=1.0)
    quarantined: bool = False
    quarantined_at: datetime | None = None
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ThreatAlert(BaseModel):
    """A detected threat against an identity."""

    model_config = ConfigDict(frozen=True)

    alert_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    identity_did: str
    entity_type: EntityType
    threat_type: ThreatType
    severity: ThreatSeverity
    confidence: float = Field(ge=0.0, le=1.0)
    description: str
    evidence: list[str] = Field(default_factory=list)
    recommended_action: ResponseAction = ResponseAction.LOG_ONLY
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class IncidentRecord(BaseModel):
    """A recorded incident with the action taken."""

    model_config = ConfigDict(frozen=True)

    incident_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    alert: ThreatAlert
    action_taken: ResponseAction
    resolved: bool = False
    resolved_at: datetime | None = None
    resolution_notes: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
