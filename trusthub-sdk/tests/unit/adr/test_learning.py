"""ADR learning, persistence and false-alarm behavior, with simulated history."""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

import pytest

from trusthub.adr.detector import BehaviorMonitor
from trusthub.adr.models import BehaviorEvent
from trusthub.adr.responder import IncidentResponder
from trusthub.constants import BehaviorEventType, EntityType, ResponseAction, ThreatType

DID = "did:trusthub:acme:worker"


def event(resource="/crm/contacts", action="read", did=DID, when=None, **details):
    return BehaviorEvent(
        identity_did=did,
        entity_type=EntityType.AGENT,
        event_type=BehaviorEventType.API_CALL,
        resource=resource,
        details={"action": action, **details},
        timestamp=when or datetime.now(timezone.utc),
    )


def add_history(monitor, per_window=10, windows=20, resources=("/crm/contacts", "/crm/notes")):
    """Write past activity straight to the database, as if it happened earlier."""
    rng = random.Random(7)
    now = datetime.now(timezone.utc)
    for w in range(2, windows + 2):
        for _ in range(per_window + rng.randint(-3, 3)):
            e = event(
                resource=rng.choice(resources),
                when=now - timedelta(seconds=300 * w - rng.random() * 290),
            )
            monitor._conn.execute(
                "INSERT INTO behavior_events VALUES (?,?,?,?,?,?,?,?,?)",
                (e.event_id, e.identity_did, e.entity_type.value, e.event_type.value,
                 e.resource, '{"action": "read"}', None, None, e.timestamp.isoformat()),
            )
    monitor._conn.commit()


@pytest.fixture
def monitor(tmp_path):
    return BehaviorMonitor(path=tmp_path / "adr.db")


def test_new_identity_is_not_scored(monitor):
    for i in range(50):
        assert monitor.record_event(event(resource=f"/r{i}")) is None
    assert monitor.get_profile(DID).anomaly_score == 0.0


def test_baseline_is_learned_without_being_asked(monitor):
    add_history(monitor)
    monitor.record_event(event())
    baseline = monitor.get_profile(DID).baseline
    assert baseline.is_ready
    assert baseline.avg_events_per_window == pytest.approx(10, abs=2)


def test_normal_work_raises_no_alert(monitor):
    add_history(monitor)
    for i in range(15):
        assert monitor.record_event(event(resource=("/crm/contacts", "/crm/notes")[i % 2])) is None


def test_quieter_than_usual_is_not_suspicious(monitor):
    add_history(monitor, per_window=60)
    monitor.record_event(event())
    assert monitor.get_profile(DID).anomaly_score == 0.0


def test_one_new_resource_is_not_an_alert(monitor):
    add_history(monitor)
    assert monitor.record_event(event(resource="/crm/reports")) is None


def test_taking_many_new_resources_is_flagged(monitor):
    add_history(monitor)
    alerts = [monitor.record_event(event(resource=f"/payroll/{i}", action="export"))
              for i in range(12)]
    found = [a for a in alerts if a]
    assert [a.threat_type for a in found] == [ThreatType.ANOMALOUS_BEHAVIOR]


def test_agent_that_always_opens_new_records_is_not_flagged(monitor):
    add_history(monitor, resources=[f"/customers/{i}" for i in range(5000)])
    alerts = [monitor.record_event(event(resource=f"/customers/new-{i}")) for i in range(12)]
    assert not any(alerts)


def test_always_busy_agent_is_not_called_rate_abuse(monitor):
    add_history(monitor, per_window=200)
    assert not any(monitor.record_event(event()) for _ in range(220))


def test_lasting_condition_gives_one_alert_per_window(monitor):
    alerts = [monitor.record_event(event()) for _ in range(160)]
    assert [a.threat_type for a in alerts if a] == [ThreatType.RATE_ABUSE]


def test_volume_alone_never_quarantines(monitor):
    responder = IncidentResponder(monitor)
    for _ in range(300):
        responder.observe(event())
    assert not monitor.is_quarantined(DID)


def test_repeated_refusals_raise_one_alert(monitor):
    alerts = [monitor.record_event(event(refused_by="policy")) for _ in range(8)]
    assert [a.threat_type for a in alerts if a] == [ThreatType.PRIVILEGE_ESCALATION]


def test_state_survives_a_restart(tmp_path):
    path = tmp_path / "adr.db"
    first = BehaviorMonitor(path=path)
    add_history(first)
    responder = IncidentResponder(first)
    first.record_event(event())
    attack = event().model_copy(
        update={"event_type": BehaviorEventType.DATA_EXFILTRATION_ATTEMPT}
    )
    incident = responder.observe(attack)
    assert incident.action_taken == ResponseAction.QUARANTINE
    first.close()

    second = BehaviorMonitor(path=path)
    again = IncidentResponder(second)
    assert second.is_quarantined(DID)
    assert second.get_profile(DID).quarantined
    assert second.get_profile(DID).baseline.is_ready
    assert len(second.get_profile(DID).recent_events) == 2
    assert [i.incident_id for i in again.get_incidents()] == [incident.incident_id]
    assert second.get_alerts()[0].evidence == [attack.event_id]
    assert again.count_unresolved() == 1
    again.resolve_incident(incident.incident_id, unquarantine=True)
    assert again.count_unresolved() == 0
    assert not second.is_quarantined(DID)


def test_release_clears_the_repeat_offender_count(monitor):
    responder = IncidentResponder(monitor)
    injection = event().model_copy(
        update={"event_type": BehaviorEventType.CONTEXT_INJECTION_ATTEMPT}
    )
    actions = []
    while not monitor.is_quarantined(DID):
        e = injection.model_copy(update={"event_id": f"e{len(actions)}"})
        actions.append(responder.observe(e).action_taken)
    assert len(actions) == 10
    monitor.unquarantine(DID)
    again = responder.observe(injection.model_copy(update={"event_id": "after"}))
    assert again.action_taken != ResponseAction.QUARANTINE


def test_incident_does_not_claim_a_block_that_did_not_happen(monitor):
    responder = IncidentResponder(monitor)
    injection = event().model_copy(
        update={"event_type": BehaviorEventType.CONTEXT_INJECTION_ATTEMPT}
    )
    assert responder.observe(injection).action_taken == ResponseAction.ALERT


def test_old_events_are_deleted_and_alerts_kept(monitor):
    old = datetime.now(timezone.utc) - timedelta(days=40)
    attack = event(when=old).model_copy(
        update={"event_type": BehaviorEventType.SHADOW_ESCAPE_ATTEMPT}
    )
    monitor.record_event(attack)
    monitor._events_since_prune = 499
    monitor.record_event(event())
    stats = monitor.get_stats()
    assert (stats["total_events"], stats["total_alerts"]) == (1, 1)
