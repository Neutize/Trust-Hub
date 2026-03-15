"""Tests for ADR IncidentResponder."""

import pytest

from trusthub.adr.detector import BehaviorMonitor
from trusthub.adr.models import BehaviorEvent, IncidentRecord, ThreatAlert
from trusthub.adr.responder import IncidentResponder
from trusthub.constants import (
    BehaviorEventType,
    EntityType,
    ResponseAction,
    ThreatSeverity,
    ThreatType,
)


@pytest.fixture
def monitor(tmp_path):
    return BehaviorMonitor(path=tmp_path / "adr.db")


@pytest.fixture
def responder(monitor):
    return IncidentResponder(monitor=monitor)


def _alert(**overrides):
    defaults = dict(
        identity_did="did:trusthub:acme:test1",
        entity_type=EntityType.AGENT,
        threat_type=ThreatType.CONTEXT_INJECTION,
        severity=ThreatSeverity.HIGH,
        confidence=0.9,
        description="Test threat",
        recommended_action=ResponseAction.BLOCK_REQUEST,
    )
    defaults.update(overrides)
    return ThreatAlert(**defaults)


class TestIncidentResponder:

    def test_respond_creates_incident(self, responder):
        alert = _alert()
        incident = responder.respond(alert)
        assert isinstance(incident, IncidentRecord)
        assert incident.action_taken == ResponseAction.BLOCK_REQUEST
        assert incident.resolved is False

    def test_respond_quarantine_action(self, responder, monitor):
        alert = _alert(recommended_action=ResponseAction.QUARANTINE)
        responder.respond(alert)
        assert monitor.is_quarantined("did:trusthub:acme:test1")

    def test_auto_respond_basic(self, responder):
        alert = _alert()
        incident = responder.auto_respond(alert)
        assert incident.action_taken == ResponseAction.BLOCK_REQUEST

    def test_auto_respond_escalates_repeat_offender(self, responder, monitor):
        """Many alerts for same identity should escalate response."""
        did = "did:trusthub:acme:repeat"
        # Generate 10 alerts directly in the monitor DB
        for i in range(10):
            event = BehaviorEvent(
                identity_did=did,
                entity_type=EntityType.AGENT,
                event_type=BehaviorEventType.CONTEXT_INJECTION_ATTEMPT,
            )
            monitor.record_event(event)

        # Now auto_respond should escalate
        alert = _alert(
            identity_did=did,
            severity=ThreatSeverity.MEDIUM,
            recommended_action=ResponseAction.ALERT,
        )
        incident = responder.auto_respond(alert)
        # Should be escalated to QUARANTINE for 10+ alerts
        assert incident.action_taken == ResponseAction.QUARANTINE

    def test_get_incidents(self, responder):
        responder.respond(_alert())
        responder.respond(_alert(identity_did="did:other"))
        incidents = responder.get_incidents()
        assert len(incidents) == 2

    def test_get_incidents_by_identity(self, responder):
        responder.respond(_alert(identity_did="did:a"))
        responder.respond(_alert(identity_did="did:b"))
        incidents = responder.get_incidents(identity_did="did:a")
        assert len(incidents) == 1

    def test_resolve_incident(self, responder):
        incident = responder.respond(_alert())
        resolved = responder.resolve_incident(
            incident.incident_id,
            notes="False positive",
        )
        assert resolved is not None
        assert resolved.resolved is True
        assert resolved.resolution_notes == "False positive"

    def test_resolve_incident_with_unquarantine(self, responder, monitor):
        alert = _alert(recommended_action=ResponseAction.QUARANTINE)
        incident = responder.respond(alert)
        assert monitor.is_quarantined("did:trusthub:acme:test1")

        responder.resolve_incident(
            incident.incident_id,
            notes="Cleared",
            unquarantine=True,
        )
        assert not monitor.is_quarantined("did:trusthub:acme:test1")

    def test_resolve_nonexistent_incident(self, responder):
        result = responder.resolve_incident("nonexistent")
        assert result is None
