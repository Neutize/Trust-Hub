"""Beacon publisher — creates and signs threat intelligence beacons."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

from trusthub.constants import (
    BeaconAlertType,
    DEFAULT_BEACON_TTL_SECONDS,
    ThreatSeverity,
)
from trusthub.crypto.signing import PQCSigner
from trusthub.crypto.keys import KeyPair
from trusthub.beacon.models import ThreatBeacon
from trusthub.beacon.store import BeaconStore


class BeaconPublisher:
    """Publishes PQC-signed threat intelligence beacons.

    Beacons are signed with the publisher's ML-DSA key to ensure
    authenticity and non-repudiation. Receiving organizations
    verify the signature before acting on the alert.
    """

    def __init__(
        self,
        org_id: str,
        publisher_did: str,
        signer: PQCSigner,
        keypair: KeyPair,
        store: BeaconStore | None = None,
        ttl_seconds: int = DEFAULT_BEACON_TTL_SECONDS,
    ) -> None:
        self._org_id = org_id
        self._publisher_did = publisher_did
        self._signer = signer
        self._keypair = keypair
        self._store = store
        self._ttl_seconds = ttl_seconds

    def publish_compromised_identity(
        self,
        subject_did: str,
        title: str,
        description: str,
        severity: ThreatSeverity = ThreatSeverity.HIGH,
        indicators: list[str] | None = None,
        federation_ids: list[str] | None = None,
    ) -> ThreatBeacon:
        """Publish a beacon alerting about a compromised identity."""
        return self._publish(
            alert_type=BeaconAlertType.COMPROMISED_IDENTITY,
            severity=severity,
            subject_did=subject_did,
            title=title,
            description=description,
            indicators=indicators or [],
            federation_ids=federation_ids or [],
        )

    def publish_malicious_skill(
        self,
        skill_id: str,
        title: str,
        description: str,
        severity: ThreatSeverity = ThreatSeverity.HIGH,
        indicators: list[str] | None = None,
        federation_ids: list[str] | None = None,
    ) -> ThreatBeacon:
        """Publish a beacon alerting about a malicious skill."""
        return self._publish(
            alert_type=BeaconAlertType.MALICIOUS_SKILL,
            severity=severity,
            subject_skill_id=skill_id,
            title=title,
            description=description,
            indicators=indicators or [],
            federation_ids=federation_ids or [],
        )

    def publish_active_threat(
        self,
        title: str,
        description: str,
        severity: ThreatSeverity = ThreatSeverity.HIGH,
        subject_did: str | None = None,
        indicators: list[str] | None = None,
        federation_ids: list[str] | None = None,
    ) -> ThreatBeacon:
        """Publish a beacon about an active threat."""
        return self._publish(
            alert_type=BeaconAlertType.ACTIVE_THREAT,
            severity=severity,
            subject_did=subject_did,
            title=title,
            description=description,
            indicators=indicators or [],
            federation_ids=federation_ids or [],
        )

    def _publish(
        self,
        alert_type: BeaconAlertType,
        severity: ThreatSeverity,
        title: str,
        description: str,
        indicators: list[str],
        federation_ids: list[str],
        subject_did: str | None = None,
        subject_skill_id: str | None = None,
    ) -> ThreatBeacon:
        """Create, sign, and store a beacon."""
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=self._ttl_seconds)

        # Create unsigned beacon
        beacon = ThreatBeacon(
            alert_type=alert_type,
            severity=severity,
            source_org=self._org_id,
            source_did=self._publisher_did,
            subject_did=subject_did,
            subject_skill_id=subject_skill_id,
            title=title,
            description=description,
            indicators=indicators,
            expires_at=expires_at,
            federation_ids=federation_ids,
        )

        # Sign the beacon content
        content_hash = self._compute_content_hash(beacon)
        signature_bytes = self._signer.sign(content_hash.encode("utf-8"), self._keypair.secret_key)

        # Create signed beacon
        signed_beacon = ThreatBeacon(
            beacon_id=beacon.beacon_id,
            alert_type=beacon.alert_type,
            severity=beacon.severity,
            source_org=beacon.source_org,
            source_did=beacon.source_did,
            subject_did=beacon.subject_did,
            subject_skill_id=beacon.subject_skill_id,
            title=beacon.title,
            description=beacon.description,
            indicators=beacon.indicators,
            signature=signature_bytes.hex(),
            signature_algorithm=self._signer.algorithm,
            published_at=beacon.published_at,
            expires_at=beacon.expires_at,
            federation_ids=beacon.federation_ids,
        )

        if self._store:
            self._store.store_beacon(signed_beacon)
        return signed_beacon

    @staticmethod
    def _compute_content_hash(beacon: ThreatBeacon) -> str:
        """Compute a deterministic hash of beacon content for signing."""
        content = json.dumps(
            {
                "beacon_id": beacon.beacon_id,
                "alert_type": beacon.alert_type.value,
                "severity": beacon.severity.value,
                "source_org": beacon.source_org,
                "source_did": beacon.source_did,
                "subject_did": beacon.subject_did,
                "subject_skill_id": beacon.subject_skill_id,
                "title": beacon.title,
                "description": beacon.description,
                "indicators": beacon.indicators,
                "published_at": beacon.published_at.isoformat(),
            },
            sort_keys=True,
        )
        return hashlib.sha3_256(content.encode("utf-8")).hexdigest()
