"""Tests for ADR BehaviorMonitor."""

import pytest

from trusthub.adr.detector import BehaviorMonitor
from trusthub.adr.models import BehaviorEvent, ThreatAlert
from trusthub.constants import (
    BehaviorEventType,
    EntityType,
    ResponseAction,
    ThreatSeverity,
    ThreatType,
)
from trusthub.exceptions import AgentQuarantinedError


@pytest.fixture
def monitor(tmp_path):
    return BehaviorMonitor(
        path=tmp_path / "adr.db",
        window_seconds=300,
        anomaly_threshold=0.7,
        max_events_per_window=5,  # low threshold for testing
    )


def _event(did="did:trusthub:acme:test1", entity_type=EntityType.AGENT,
           event_type=BehaviorEventType.API_CALL, **kwargs):
    return BehaviorEvent(
        identity_did=did,
        entity_type=entity_type,
        event_type=event_type,
        **kwargs,
    )


class TestBehaviorMonitor:

    def test_record_normal_event_no_alert(self, monitor):
        alert = monitor.record_event(_event())
        assert alert is None

    def test_context_injection_triggers_alert(self, monitor):
        alert = monitor.record_event(
            _event(event_type=BehaviorEventType.CONTEXT_INJECTION_ATTEMPT)
        )
        assert alert is not None
        assert alert.threat_type == ThreatType.CONTEXT_INJECTION
        assert alert.severity == ThreatSeverity.HIGH

    def test_data_exfiltration_triggers_critical(self, monitor):
        alert = monitor.record_event(
            _event(event_type=BehaviorEventType.DATA_EXFILTRATION_ATTEMPT)
        )
        assert alert is not None
        assert alert.threat_type == ThreatType.DATA_EXFILTRATION
        assert alert.severity == ThreatSeverity.CRITICAL
        assert alert.recommended_action == ResponseAction.QUARANTINE

    def test_privilege_escalation_triggers_alert(self, monitor):
        alert = monitor.record_event(
            _event(event_type=BehaviorEventType.PRIVILEGE_ESCALATION_ATTEMPT)
        )
        assert alert is not None
        assert alert.threat_type == ThreatType.PRIVILEGE_ESCALATION

    def test_shadow_escape_triggers_critical(self, monitor):
        alert = monitor.record_event(
            _event(event_type=BehaviorEventType.SHADOW_ESCAPE_ATTEMPT)
        )
        assert alert is not None
        assert alert.threat_type == ThreatType.SHADOW_ESCAPE
        assert alert.severity == ThreatSeverity.CRITICAL

    def test_rate_abuse_detection(self, monitor):
        """Exceeding max_events_per_window triggers rate abuse."""
        alerts = []
        for i in range(7):
            alert = monitor.record_event(_event(resource=f"/api/resource_{i}"))
            if alert:
                alerts.append(alert)
        # Should get a rate abuse alert after exceeding 5 events
        rate_alerts = [a for a in alerts if a.threat_type == ThreatType.RATE_ABUSE]
        assert len(rate_alerts) >= 1
        assert rate_alerts[0].recommended_action == ResponseAction.THROTTLE

    def test_brute_force_detection(self, monitor):
        """5+ failed logins trigger brute force alert."""
        alerts = []
        for i in range(6):
            alert = monitor.record_event(_event(
                event_type=BehaviorEventType.LOGIN_ATTEMPT,
                details={"success": "false"},
            ))
            if alert:
                alerts.append(alert)
        brute = [a for a in alerts if a.threat_type == ThreatType.BRUTE_FORCE]
        assert len(brute) >= 1

    def test_human_entity_type_works(self, monitor):
        """ADR works for human identities too."""
        alert = monitor.record_event(
            _event(
                did="did:trusthub:acme:human1",
                entity_type=EntityType.HUMAN,
                event_type=BehaviorEventType.DATA_EXFILTRATION_ATTEMPT,
            )
        )
        assert alert is not None
        assert alert.entity_type == EntityType.HUMAN
        assert alert.threat_type == ThreatType.DATA_EXFILTRATION

    def test_organization_entity_type_works(self, monitor):
        alert = monitor.record_event(
            _event(
                did="did:trusthub:acme:org1",
                entity_type=EntityType.ORGANIZATION,
                event_type=BehaviorEventType.PRIVILEGE_ESCALATION_ATTEMPT,
            )
        )
        assert alert is not None
        assert alert.entity_type == EntityType.ORGANIZATION

    def test_quarantine_blocks_further_events(self, monitor):
        monitor.quarantine("did:trusthub:acme:bad1", "test quarantine")
        with pytest.raises(AgentQuarantinedError):
            monitor.record_event(_event(did="did:trusthub:acme:bad1"))

    def test_unquarantine_allows_events(self, monitor):
        monitor.quarantine("did:trusthub:acme:bad1", "test")
        monitor.unquarantine("did:trusthub:acme:bad1")
        alert = monitor.record_event(_event(did="did:trusthub:acme:bad1"))
        # Should not raise

    def test_is_quarantined(self, monitor):
        assert monitor.is_quarantined("did:trusthub:acme:test1") is False
        monitor.quarantine("did:trusthub:acme:test1", "reason")
        assert monitor.is_quarantined("did:trusthub:acme:test1") is True

    def test_get_profile(self, monitor):
        monitor.record_event(_event())
        profile = monitor.get_profile("did:trusthub:acme:test1")
        assert profile is not None
        assert profile.identity_did == "did:trusthub:acme:test1"
        assert profile.entity_type == EntityType.AGENT
        assert len(profile.recent_events) == 1

    def test_get_alerts(self, monitor):
        monitor.record_event(
            _event(event_type=BehaviorEventType.CONTEXT_INJECTION_ATTEMPT)
        )
        alerts = monitor.get_alerts()
        assert len(alerts) == 1
        assert alerts[0].threat_type == ThreatType.CONTEXT_INJECTION

    def test_get_alerts_by_identity(self, monitor):
        monitor.record_event(
            _event(did="did:a", event_type=BehaviorEventType.CONTEXT_INJECTION_ATTEMPT)
        )
        monitor.record_event(
            _event(did="did:b", event_type=BehaviorEventType.SHADOW_ESCAPE_ATTEMPT)
        )
        alerts = monitor.get_alerts(identity_did="did:a")
        assert len(alerts) == 1
        assert alerts[0].identity_did == "did:a"

    def test_get_stats(self, monitor):
        monitor.record_event(_event())
        monitor.record_event(
            _event(event_type=BehaviorEventType.CONTEXT_INJECTION_ATTEMPT)
        )
        stats = monitor.get_stats()
        assert stats["total_events"] == 2
        assert stats["total_alerts"] == 1
        assert stats["quarantined_identities"] == 0

    def test_update_baseline(self, monitor):
        for i in range(15):
            monitor.record_event(_event(resource=f"/api/r{i % 3}"))
        baseline = monitor.update_baseline("did:trusthub:acme:test1")
        assert baseline.sample_count > 0
        assert len(baseline.common_event_types) > 0
