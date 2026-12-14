"""Slow, quiet misuse, through the same entry point the hosted service uses."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from trusthub.adr.detector import BehaviorMonitor
from trusthub.adr.models import BehaviorEvent
from trusthub.adr.responder import IncidentResponder
from trusthub.adr.slow import SlowMisuse
from trusthub.constants import BehaviorEventType, EntityType
from trusthub.exceptions import AgentQuarantinedError

DAY = 86_400
A = "did:trusthub:acme:a1"
START = datetime(2026, 11, 2, tzinfo=timezone.utc).timestamp()


class Office:
    def __init__(self, path, mode=None):
        self.path = path
        self.open()
        if mode:
            self.slow.mode = mode

    def open(self):
        self.monitor = BehaviorMonitor(self.path / "adr.db")
        self.slow = SlowMisuse(self.monitor)
        self.responder = IncidentResponder(self.monitor, slow=self.slow)

    def restart(self, clean=True):
        if clean:
            self.slow.save()
        self.monitor.close()
        self.open()

    def act(self, at, place, agent=A):
        return self.responder.observe(BehaviorEvent(
            identity_did=agent, entity_type=EntityType.AGENT, resource=place,
            event_type=BehaviorEventType.API_CALL,
            timestamp=datetime.fromtimestamp(START + at, timezone.utc)))

    def work(self, days=6, agent=A):
        for day in range(days):
            for i in range(40):
                assert self.act(day * DAY + 9 * 3600 + i * 300, f"/crm/{i % 4}", agent) is None

    def snoop(self, day=6, count=60):
        """One report every five minutes. Never loud."""
        for i in range(count):
            incident = self.act(day * DAY + 9 * 3600 + i * 300, f"/finance/report-{i}")
            if incident:
                return i + 1, incident
        return None


@pytest.fixture
def office(tmp_path):
    return lambda mode=None: Office(tmp_path, mode)


def test_by_default_it_warns_and_stops_nobody(office):
    office = office()
    office.work()
    seen, incident = office.snoop()
    assert seen < 40 and incident.action_taken.value == "alert"
    assert "never used before" in incident.alert.description
    assert not office.monitor.is_quarantined(A)
    assert office.snoop(count=20) is None  # one warning a day, not one for every action
    assert office.monitor.get_alerts(A)[0].alert_id == incident.alert.alert_id


def test_in_stop_mode_the_agent_is_shut_off(office):
    office = office("stop")
    office.work()
    assert office.snoop()[1].action_taken.value == "quarantine"
    with pytest.raises(AgentQuarantinedError):
        office.act(7 * DAY, "/crm/1")


def test_off_is_off(office):
    office = office("off")
    office.work()
    assert office.snoop() is None


def test_what_it_learned_survives_a_restart(office):
    office = office("stop")
    office.work()
    office.restart()
    assert office.slow.mode == "stop"
    office.act(6 * DAY, "/crm/1")
    office.restart()
    assert office.snoop() is not None


def test_restarting_does_not_give_an_attacker_a_clean_slate(office):
    office = office("stop")
    office.work()
    for part in range(20):  # three reports, restart, three more
        for i in range(3):
            if office.act(6 * DAY + 9 * 3600 + part * 900 + i * 300, f"/finance/{part}-{i}"):
                return
        office.restart()
    pytest.fail("not noticed")


def test_after_a_false_alarm_the_new_work_is_usual(office):
    office = office("stop")
    office.work()
    office.snoop()
    office.responder.release(A)
    for i in range(30):
        assert office.act(8 * DAY + 9 * 3600 + i * 300, "/finance/report-1") is None


def test_after_an_attack_its_work_is_learned_again(office):
    office = office("stop")
    office.work()
    office.snoop()
    office.responder.release(A, was_attack=True)
    assert office.slow.status()["agents"] == 0


def test_release_finds_the_agent_in_any_case(office):
    office = office("stop")
    office.work()
    office.snoop()
    office.responder.release(A.upper())
    assert office.act(6 * DAY + 20 * 3600, "/crm/1") is None


def test_several_agents_that_each_take_little_are_reported_once(office):
    office = office("stop")
    told = []
    for n in range(7):
        office.work(agent=f"{A}{n}")
    for n in range(7):
        told.append(office.act(6 * DAY + n * 60, f"/board/{n}", f"{A}{n}"))
    assert [t is not None for t in told] == [False] * 4 + [True] + [False] * 2
    assert "5 agents used /board" in told[4].alert.description
    assert told[4].action_taken.value == "alert"


def test_many_agents_do_not_fill_memory_or_disk(office, monkeypatch):
    from trusthub.adr import slow

    monkeypatch.setattr(slow, "MAX_AGENTS", 100)
    office = office()
    for i in range(300):
        office.act(i, "/crm/1", f"{A}-{i}")
    assert len(office.slow._watched) <= slow.MAX_IN_MEMORY
    assert office.slow.status()["agents"] <= 100


def test_saved_files_do_not_list_what_was_used(office, tmp_path):
    office = office()
    office.act(0, "/patients/jane-roe")
    office.slow.save()
    state = office.monitor._conn.execute("SELECT state FROM slow_watchers").fetchone()[0]
    assert "jane" not in state
