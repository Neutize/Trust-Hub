"""Beacon data models — threat intelligence alerts and subscriptions."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field

from trusthub.constants import BeaconAlertType, ThreatSeverity


class ThreatBeacon(BaseModel):
    """A PQC-signed threat intelligence beacon shared across organizations."""

    model_config = ConfigDict(frozen=True)

    beacon_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    alert_type: BeaconAlertType
    severity: ThreatSeverity
    source_org: str
    source_did: str  # DID of the publisher
    subject_did: str | None = None  # compromised identity, if applicable
    subject_skill_id: str | None = None  # malicious skill, if applicable
    title: str
    description: str
    indicators: list[str] = Field(default_factory=list)  # IOCs
    signature: str = ""  # PQC signature over the beacon content
    signature_algorithm: str = ""
    published_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None
    federation_ids: list[str] = Field(default_factory=list)  # target federations


class BeaconSubscription(BaseModel):
    """A subscription to receive threat beacons."""

    model_config = ConfigDict(frozen=True)

    subscription_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    subscriber_org: str
    subscriber_did: str
    alert_types: list[BeaconAlertType] = Field(
        default_factory=lambda: list(BeaconAlertType)
    )
    min_severity: ThreatSeverity = ThreatSeverity.LOW
    federation_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    active: bool = True
