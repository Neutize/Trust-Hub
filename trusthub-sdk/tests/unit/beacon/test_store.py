"""Tests for Beacon store."""

import pytest
from datetime import datetime, timezone, timedelta

from trusthub.beacon.models import ThreatBeacon
from trusthub.beacon.store import BeaconStore
from trusthub.constants import BeaconAlertType, ThreatSeverity


@pytest.fixture
def store(tmp_path):
    return BeaconStore(path=tmp_path / "beacon.db")


def _beacon(**overrides):
    defaults = dict(
        alert_type=BeaconAlertType.COMPROMISED_IDENTITY,
        severity=ThreatSeverity.HIGH,
        source_org="acme",
        source_did="did:trusthub:acme:publisher1",
        subject_did="did:trusthub:acme:compromised1",
        title="Test Beacon",
        description="Test description",
        indicators=["indicator1", "indicator2"],
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    defaults.update(overrides)
    return ThreatBeacon(**defaults)


class TestBeaconStore:

    def test_store_and_retrieve(self, store):
        beacon = _beacon()
        store.store_beacon(beacon)
        retrieved = store.get_beacon(beacon.beacon_id)
        assert retrieved is not None
        assert retrieved.beacon_id == beacon.beacon_id
        assert retrieved.title == "Test Beacon"

    def test_get_nonexistent(self, store):
        assert store.get_beacon("nonexistent") is None

    def test_get_beacons_no_filter(self, store):
        store.store_beacon(_beacon())
        store.store_beacon(_beacon())
        beacons = store.get_beacons()
        assert len(beacons) == 2

    def test_get_beacons_filter_by_type(self, store):
        store.store_beacon(_beacon(alert_type=BeaconAlertType.COMPROMISED_IDENTITY))
        store.store_beacon(_beacon(alert_type=BeaconAlertType.MALICIOUS_SKILL))
        beacons = store.get_beacons(alert_type=BeaconAlertType.COMPROMISED_IDENTITY)
        assert len(beacons) == 1
        assert beacons[0].alert_type == BeaconAlertType.COMPROMISED_IDENTITY

    def test_get_beacons_filter_by_severity(self, store):
        store.store_beacon(_beacon(severity=ThreatSeverity.HIGH))
        store.store_beacon(_beacon(severity=ThreatSeverity.LOW))
        beacons = store.get_beacons(severity=ThreatSeverity.HIGH)
        assert len(beacons) == 1

    def test_get_beacons_filter_by_org(self, store):
        store.store_beacon(_beacon(source_org="acme"))
        store.store_beacon(_beacon(source_org="globex"))
        beacons = store.get_beacons(source_org="acme")
        assert len(beacons) == 1

    def test_get_by_subject(self, store):
        store.store_beacon(_beacon(subject_did="did:a"))
        store.store_beacon(_beacon(subject_did="did:b"))
        store.store_beacon(_beacon(subject_did="did:a"))
        beacons = store.get_by_subject("did:a")
        assert len(beacons) == 2

    def test_get_stats(self, store):
        store.store_beacon(_beacon(
            alert_type=BeaconAlertType.COMPROMISED_IDENTITY,
            severity=ThreatSeverity.HIGH,
        ))
        store.store_beacon(_beacon(
            alert_type=BeaconAlertType.MALICIOUS_SKILL,
            severity=ThreatSeverity.CRITICAL,
        ))
        stats = store.get_stats()
        assert stats["total_beacons"] == 2
        assert "compromised_identity" in stats["by_alert_type"]
        assert "high" in stats["by_severity"]

    def test_store_beacon_upsert(self, store):
        """Storing same beacon_id should replace."""
        beacon = _beacon()
        store.store_beacon(beacon)
        updated = ThreatBeacon(
            beacon_id=beacon.beacon_id,
            alert_type=beacon.alert_type,
            severity=ThreatSeverity.CRITICAL,  # changed
            source_org=beacon.source_org,
            source_did=beacon.source_did,
            title="Updated",
            description=beacon.description,
        )
        store.store_beacon(updated)
        retrieved = store.get_beacon(beacon.beacon_id)
        assert retrieved.title == "Updated"
        assert retrieved.severity == ThreatSeverity.CRITICAL

    def test_limit(self, store):
        for i in range(10):
            store.store_beacon(_beacon())
        beacons = store.get_beacons(limit=3)
        assert len(beacons) == 3
