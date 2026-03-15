"""Beacon receiver — verifies and processes incoming threat beacons."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone

from trusthub.constants import ThreatSeverity
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import BeaconExpiredError, BeaconVerificationError
from trusthub.identity.resolver import DIDResolver
from trusthub.beacon.models import BeaconSubscription, ThreatBeacon
from trusthub.beacon.store import BeaconStore

logger = logging.getLogger(__name__)


class BeaconReceiver:
    """Receives and verifies PQC-signed threat beacons.

    Validates the signature against the publisher's DID document,
    checks expiration, and filters based on subscription preferences.
    """

    def __init__(
        self,
        org_id: str,
        subscriber_did: str,
        resolver: DIDResolver,
        store: BeaconStore | None = None,
        subscriptions: list[BeaconSubscription] | None = None,
    ) -> None:
        self._org_id = org_id
        self._subscriber_did = subscriber_did
        self._resolver = resolver
        self._store = store
        self._subscriptions = subscriptions or []
        self._handlers: list = []  # callbacks for received beacons

    def add_subscription(self, subscription: BeaconSubscription) -> None:
        """Add a beacon subscription filter."""
        self._subscriptions.append(subscription)

    def on_beacon(self, handler) -> None:
        """Register a callback for when a beacon is received and verified."""
        self._handlers.append(handler)

    def receive(self, beacon: ThreatBeacon) -> bool:
        """Process an incoming beacon.

        Returns True if the beacon was accepted, False if filtered out.
        Raises BeaconVerificationError if signature verification fails.
        Raises BeaconExpiredError if the beacon has expired.
        """
        # Check expiration
        if beacon.expires_at and beacon.expires_at < datetime.now(timezone.utc):
            raise BeaconExpiredError(f"Beacon {beacon.beacon_id} has expired")

        # Verify PQC signature
        if beacon.signature:
            self._verify_signature(beacon)

        # Check subscription filters
        if not self._matches_subscription(beacon):
            return False

        # Store and notify handlers
        if self._store:
            self._store.store_beacon(beacon)

        for handler in self._handlers:
            try:
                handler(beacon)
            except Exception as e:
                logger.warning("Beacon handler error: %s", e)

        return True

    def _verify_signature(self, beacon: ThreatBeacon) -> None:
        """Verify the beacon's PQC signature against the publisher's public key."""
        # Resolve the publisher's DID to get their public key
        doc = self._resolver.resolve(beacon.source_did)
        if not doc:
            raise BeaconVerificationError(
                f"Cannot resolve publisher DID: {beacon.source_did}"
            )

        # Find the signing verification method
        public_key = None
        for vm in doc.verification_methods:
            if vm.get("type") in ("PostQuantumSignature2024",):
                public_key = bytes.fromhex(vm["publicKeyHex"])
                break

        if not public_key:
            raise BeaconVerificationError(
                f"No PQC signing key found for {beacon.source_did}"
            )

        # Recompute content hash and verify
        content_hash = self._compute_content_hash(beacon)
        signer = PQCSigner()
        try:
            valid = signer.verify(
                content_hash.encode("utf-8"),
                bytes.fromhex(beacon.signature),
                public_key,
            )
            if not valid:
                raise BeaconVerificationError(
                    f"Invalid signature on beacon {beacon.beacon_id}"
                )
        except Exception as e:
            raise BeaconVerificationError(
                f"Signature verification failed for beacon {beacon.beacon_id}: {e}"
            ) from e

    def _matches_subscription(self, beacon: ThreatBeacon) -> bool:
        """Check if a beacon matches any active subscription."""
        if not self._subscriptions:
            return True  # no filters = accept all

        severity_order = {
            ThreatSeverity.LOW: 0,
            ThreatSeverity.MEDIUM: 1,
            ThreatSeverity.HIGH: 2,
            ThreatSeverity.CRITICAL: 3,
        }

        for sub in self._subscriptions:
            if not sub.active:
                continue
            if beacon.alert_type not in sub.alert_types:
                continue
            if severity_order.get(beacon.severity, 0) < severity_order.get(sub.min_severity, 0):
                continue
            if sub.federation_ids and not any(
                fid in beacon.federation_ids for fid in sub.federation_ids
            ):
                continue
            return True
        return False

    @staticmethod
    def _compute_content_hash(beacon: ThreatBeacon) -> str:
        """Recompute the content hash for signature verification."""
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
