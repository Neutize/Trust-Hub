"""Tests for Beacon publisher and receiver."""

import pytest
from datetime import datetime, timezone, timedelta

from trusthub.beacon.models import BeaconSubscription, ThreatBeacon
from trusthub.beacon.publisher import BeaconPublisher
from trusthub.beacon.receiver import BeaconReceiver
from trusthub.beacon.store import BeaconStore
from trusthub.constants import BeaconAlertType, MLDSALevel, ThreatSeverity
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import BeaconExpiredError
from trusthub.identity.resolver import DIDResolver


@pytest.fixture
def signer():
    return PQCSigner(MLDSALevel.LEVEL_2)


@pytest.fixture
def keypair(signer):
    return signer.generate_keypair()


@pytest.fixture
def store(tmp_path):
    return BeaconStore(path=tmp_path / "beacon.db")


@pytest.fixture
def publisher(signer, keypair, store):
    return BeaconPublisher(
        org_id="acme",
        publisher_did="did:trusthub:acme:publisher1",
        signer=signer,
        keypair=keypair,
        store=store,
        ttl_seconds=3600,
    )


class TestBeaconPublisher:

    def test_publish_compromised_identity(self, publisher):
        beacon = publisher.publish_compromised_identity(
            subject_did="did:trusthub:acme:victim1",
            title="Compromised agent",
            description="Key material leaked",
        )
        assert isinstance(beacon, ThreatBeacon)
        assert beacon.alert_type == BeaconAlertType.COMPROMISED_IDENTITY
        assert beacon.severity == ThreatSeverity.HIGH
        assert beacon.source_org == "acme"
        assert beacon.signature != ""
        assert beacon.subject_did == "did:trusthub:acme:victim1"

    def test_publish_malicious_skill(self, publisher):
        beacon = publisher.publish_malicious_skill(
            skill_id="abc123",
            title="Malicious tool",
            description="Tool replaced with malware",
            severity=ThreatSeverity.CRITICAL,
        )
        assert beacon.alert_type == BeaconAlertType.MALICIOUS_SKILL
        assert beacon.subject_skill_id == "abc123"

    def test_publish_active_threat(self, publisher):
        beacon = publisher.publish_active_threat(
            title="Active attack",
            description="Ongoing brute force attack",
            indicators=["ip:192.168.1.1"],
        )
        assert beacon.alert_type == BeaconAlertType.ACTIVE_THREAT

    def test_beacon_stored(self, publisher, store):
        beacon = publisher.publish_compromised_identity(
            subject_did="did:victim",
            title="Test",
            description="Test",
        )
        retrieved = store.get_beacon(beacon.beacon_id)
        assert retrieved is not None

    def test_beacon_has_expiration(self, publisher):
        beacon = publisher.publish_active_threat(
            title="Test", description="Test",
        )
        assert beacon.expires_at is not None
        assert beacon.expires_at > datetime.now(timezone.utc)

    def test_beacon_with_federation_ids(self, publisher):
        beacon = publisher.publish_active_threat(
            title="Fed alert",
            description="Cross-org threat",
            federation_ids=["fed-banking-001"],
        )
        assert "fed-banking-001" in beacon.federation_ids


class TestBeaconReceiver:

    def test_receive_accepts_valid_beacon(self, tmp_path):
        resolver = DIDResolver()
        store = BeaconStore(path=tmp_path / "recv.db")
        receiver = BeaconReceiver(
            org_id="globex",
            subscriber_did="did:trusthub:globex:sub1",
            resolver=resolver,
            store=store,
        )
        # Beacon without signature (skips verification)
        beacon = ThreatBeacon(
            alert_type=BeaconAlertType.ACTIVE_THREAT,
            severity=ThreatSeverity.HIGH,
            source_org="acme",
            source_did="did:trusthub:acme:pub1",
            title="Test alert",
            description="Test",
        )
        accepted = receiver.receive(beacon)
        assert accepted is True

    def test_receive_rejects_expired_beacon(self, tmp_path):
        resolver = DIDResolver()
        receiver = BeaconReceiver(
            org_id="globex",
            subscriber_did="did:trusthub:globex:sub1",
            resolver=resolver,
        )
        expired = ThreatBeacon(
            alert_type=BeaconAlertType.ACTIVE_THREAT,
            severity=ThreatSeverity.HIGH,
            source_org="acme",
            source_did="did:trusthub:acme:pub1",
            title="Expired",
            description="Test",
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        )
        with pytest.raises(BeaconExpiredError):
            receiver.receive(expired)

    def test_subscription_filter_by_type(self, tmp_path):
        resolver = DIDResolver()
        receiver = BeaconReceiver(
            org_id="globex",
            subscriber_did="did:trusthub:globex:sub1",
            resolver=resolver,
            subscriptions=[
                BeaconSubscription(
                    subscriber_org="globex",
                    subscriber_did="did:sub",
                    alert_types=[BeaconAlertType.MALICIOUS_SKILL],
                ),
            ],
        )
        # This beacon type doesn't match the subscription
        beacon = ThreatBeacon(
            alert_type=BeaconAlertType.ACTIVE_THREAT,
            severity=ThreatSeverity.HIGH,
            source_org="acme",
            source_did="did:pub",
            title="Filtered out",
            description="Test",
        )
        accepted = receiver.receive(beacon)
        assert accepted is False

    def test_subscription_filter_by_severity(self, tmp_path):
        resolver = DIDResolver()
        receiver = BeaconReceiver(
            org_id="globex",
            subscriber_did="did:sub",
            resolver=resolver,
            subscriptions=[
                BeaconSubscription(
                    subscriber_org="globex",
                    subscriber_did="did:sub",
                    min_severity=ThreatSeverity.HIGH,
                ),
            ],
        )
        low_beacon = ThreatBeacon(
            alert_type=BeaconAlertType.ACTIVE_THREAT,
            severity=ThreatSeverity.LOW,
            source_org="acme",
            source_did="did:pub",
            title="Low sev",
            description="Test",
        )
        assert receiver.receive(low_beacon) is False

        high_beacon = ThreatBeacon(
            alert_type=BeaconAlertType.ACTIVE_THREAT,
            severity=ThreatSeverity.CRITICAL,
            source_org="acme",
            source_did="did:pub",
            title="Critical",
            description="Test",
        )
        assert receiver.receive(high_beacon) is True

    def test_on_beacon_callback(self, tmp_path):
        resolver = DIDResolver()
        receiver = BeaconReceiver(
            org_id="globex",
            subscriber_did="did:sub",
            resolver=resolver,
        )
        received = []
        receiver.on_beacon(lambda b: received.append(b))

        beacon = ThreatBeacon(
            alert_type=BeaconAlertType.ACTIVE_THREAT,
            severity=ThreatSeverity.HIGH,
            source_org="acme",
            source_did="did:pub",
            title="Callback test",
            description="Test",
        )
        receiver.receive(beacon)
        assert len(received) == 1
        assert received[0].title == "Callback test"
