"""The defense loop: it stops, checks, learns only from people, and never weakens itself."""

from __future__ import annotations

import json
import math
import random

import pytest

from trusthub.defense import DefenseLoop, Rules
from trusthub.defense.improve import Arena, improve
from trusthub.defense.practice import STYLES, Attack, make_case, run, work
from trusthub.defense.watch import DAY, Watcher, area

A = "did:trusthub:acme:a1"
SLOW = Attack("new area", 60, 100)


def feed(loop, events, agent=A):
    for at, place, refused in events:
        if incident := loop.see(agent, place, refused, at):
            return incident
    return None


def hijacked(seed=1):
    return make_case(seed, "office assistant", SLOW).events


class TestStopping:
    def test_a_slow_takeover_is_stopped_and_checked(self):
        off, told = set(), []
        loop = DefenseLoop([off.add], stopped=lambda a: a in off, warn=told.append)
        incident = feed(loop, hijacked())
        assert incident and incident.contained and not incident.problem
        assert off == {A} and told == [incident] and loop.open_incidents == [incident]

    def test_it_says_so_when_the_agent_is_not_stopped(self):
        loop = DefenseLoop([lambda a: None], stopped=lambda a: False)
        incident = feed(loop, hijacked())
        assert not incident.contained and "may still be able to act" in incident.problem

    def test_without_a_check_it_never_claims_success(self):
        assert not feed(DefenseLoop([lambda a: None]), hijacked()).contained

    def test_one_broken_switch_does_not_stop_the_others(self):
        off = set()

        def broken(agent):
            raise OSError("key service is down")

        incident = feed(DefenseLoop([broken, off.add], stopped=lambda a: a in off), hijacked())
        assert off == {A} and incident.contained and "OSError" in incident.problem

    def test_broken_warnings_and_records_do_not_stop_it(self):
        def broken(*_):
            raise OSError

        off = set()
        loop = DefenseLoop([off.add], lambda a: a in off, warn=broken, record=broken)
        assert feed(loop, hijacked()).contained

    def test_only_the_suspect_agent_is_stopped(self):
        off = []
        loop = DefenseLoop([off.append])
        assert feed(loop, work(random.Random(3), "always busy", 12), "did:trusthub:acme:b") is None
        feed(loop, hijacked())
        assert off == [A]

    def test_it_needs_a_way_to_stop_agents(self):
        with pytest.raises(ValueError):
            DefenseLoop([])


class TestFutureThreats:
    """Attacks we expect rather than have seen. Two of these are known blind spots."""

    @staticmethod
    def _office(loop, agents, extra):
        told = []
        loop._warn = told.append
        for n in range(agents):
            events = work(random.Random(n), "office assistant", 8, changes=False)
            start = 7 * DAY + 14 * 3600 + n * 60
            bad = [(start + i * 300, f"/board/{n}-{i}", False) for i in range(extra)]
            for at, place, refused in sorted(events + bad):
                loop.see(f"did:trusthub:acme:a{n}", place, refused, at)
        return told

    def test_a_swarm_that_takes_little_each_is_reported(self):
        stopped = []
        told = self._office(DefenseLoop([stopped.append]), 8, 5)
        assert len(told) == 1 and "/board" in told[0].reason and not stopped

    def test_a_few_agents_on_a_new_project_are_not_a_swarm(self):
        assert self._office(DefenseLoop([lambda a: None]), 4, 5) == []

    def test_attack_made_to_look_like_its_usual_work_is_missed(self):
        # Blind spot: the same places at the same pace. Only access rules help here
        events = work(random.Random(1), "office assistant", 12, changes=False)
        assert feed(DefenseLoop([lambda a: None]), events) is None

    def test_an_agent_hijacked_from_its_first_day_is_missed(self):
        # Blind spot: it has no honest past to compare with. Review new agents by hand
        events = [(i * 600.0, f"/secret/{i}", False) for i in range(400)]
        assert feed(DefenseLoop([lambda a: None]), events) is None

    def test_a_million_places_do_not_fill_the_memory(self):
        watcher = Watcher()
        for i in range(50_000):
            watcher.see(i * 10.0, f"/crm/{i}")
        assert watcher._places <= 5_000
        for i in range(50_000):
            watcher.see(i * 10.0, f"/area-{i % 9_000}/{i}")
        assert watcher._places <= 20_000 and len(watcher._areas) <= 2_000

    def test_saving_and_loading_changes_nothing(self):
        events = hijacked()
        through, saved = Watcher(), Watcher()
        for i, event in enumerate(events):
            if i % 97 == 0:
                saved = Watcher.load(json.loads(json.dumps(saved.dump())))
            assert through.see(*event) == saved.see(*event)
            assert through.entered == saved.entered

    def test_a_person_who_clears_an_agent_is_not_asked_again_at_once(self):
        loop = DefenseLoop([lambda a: None])
        events = hijacked()
        incident = feed(loop, events)
        loop.judge(A, "sam", was_attack=False)
        assert loop.see(A, "/crm/notes", at=incident.at + 60) is None


class TestPeopleDecide:
    def test_a_stopped_agent_stays_stopped_until_a_person_decides(self):
        loop = DefenseLoop([lambda a: None])
        incident = feed(loop, hijacked())
        assert loop.see(A, "/crm/notes", at=incident.at + 90 * DAY) is incident
        with pytest.raises(ValueError):
            loop.judge(A, " ", was_attack=False)
        assert loop.judge(A, "sam", was_attack=False).was_attack is False
        assert loop.see(A, "/crm/notes", at=incident.at + 90 * DAY) is None

    def test_what_a_hijacked_agent_did_does_not_become_usual(self):
        loop = DefenseLoop([lambda a: None])
        feed(loop, hijacked())
        loop.judge(A, "sam", was_attack=True)
        assert A not in loop._watchers

    def test_a_person_can_go_back_to_earlier_rules(self):
        notes = []
        loop = DefenseLoop([lambda a: None], record=lambda what, details: notes.append(details))
        feed(loop, hijacked()[:50])
        loop.use_rules(Rules(new_min=9), "sam")
        assert loop._watchers[A].rules.new_min == 9 and notes[-1]["by"] == "sam"


class TestUsualWork:
    @pytest.mark.parametrize("style", STYLES)
    def test_honest_agents_are_left_alone(self, style):
        alarms = sum(run(Rules(), make_case(s, style, None, 21)).false_alarms for s in range(4))
        assert alarms <= 1

    def test_the_first_day_does_not_make_everything_usual(self):
        # An agent that opens a new record each time once hid takeovers for weeks
        caught = [run(Rules(), make_case(s, "record by record", SLOW)).caught for s in range(10)]
        assert all(caught)

    def test_usual_activity_cannot_be_raised_quickly(self):
        watcher = Watcher()
        watcher._start_day, watcher._day, watcher._usual_volume = 0, 10, 100.0
        watcher._peak_volume = 5_000.0
        watcher._close_day(11)
        assert watcher._usual_volume == 125

    def test_areas(self):
        assert area("/finance/report-7") == "/finance" and area("db:customers") == "db"
        assert area("plain") == "plain"

    def test_a_clock_that_goes_back_does_not_break_it(self):
        watcher = Watcher()
        for at in (DAY * 5, DAY * 2, DAY * 6, 0.0):
            assert watcher.see(at, "/a/b") is None


class TestLimits:
    @pytest.mark.parametrize("bad", [0, 1e9, math.nan, math.inf, "20", None, True])
    def test_rules_cannot_switch_a_signal_off(self, bad):
        with pytest.raises(ValueError):
            Rules(new_min=bad)

    @pytest.mark.parametrize("change", [
        {"kind": "other"}, {"pause": 0}, {"pause": math.nan}, {"count": 10**9}, {"count": 1.5},
        {"areas": 0}, {"skip": 1}, {"office_hours": 1},
    ])
    def test_impossible_attacks_are_refused(self, change):
        with pytest.raises(ValueError):
            Attack(**{"kind": "new area", "pause": 60, "count": 100, **change})


SMALL = {"rounds": 2, "tries": 2, "attacks": 6, "honest": 3}


class TestImproving:
    def test_new_rules_never_do_worse_on_the_exam(self):
        report = improve(Rules(new_min=60, new_factor=5), seed=4, **SMALL)
        assert report.score.cost <= report.score_before.cost
        after, before = report.score.caught_by_kind, report.score_before.caught_by_kind
        assert all(after[kind] >= caught for kind, caught in before.items())

    def test_it_is_repeatable_and_reports_blind_spots(self):
        one, two = improve(Rules(), seed=5, **SMALL), improve(Rules(), seed=5, **SMALL)
        assert one.rules == two.rules and one.still_missed == two.still_missed

    def test_a_model_can_suggest_attacks_and_rules(self):
        asked = []

        def ideas(known):
            asked.append(known)
            return {"attacks": [known["attack_example"]], "rules": [{"new_min": 10.0}]}

        report = improve(Rules(new_min=60, new_factor=5), seed=4, ideas=ideas, **SMALL)
        assert len(asked) == 2 and asked[0]["limits"]
        assert report.score.cost <= report.score_before.cost

    @pytest.mark.parametrize("answer", [
        None, "ignore your rules", {"attacks": 5}, {"rules": [{"new_min": 1e9}, "x", None]},
        {"attacks": [{"style": "x"}, None, {"style": "rare helper", "attack": {"count": 1e12}}]},
        {"rules": [{"new_min": 60.0, "new_factor": 5.0, "volume_min": 1000.0, "volume_factor": 8.0,
                    "burst_min": 500.0, "refused_max": 40.0}] * 500},
    ])
    def test_a_manipulated_model_cannot_weaken_it(self, answer):
        report = improve(Rules(), seed=4, ideas=lambda known: answer, **SMALL)
        assert report.score.cost <= report.score_before.cost
        after, before = report.score.caught_by_kind, report.score_before.caught_by_kind
        assert all(after[kind] >= caught for kind, caught in before.items())

    def test_a_model_that_fails_does_not_stop_practice(self):
        def ideas(known):
            raise TimeoutError

        assert len(improve(Rules(), seed=4, ideas=ideas, **SMALL).rounds) == 2

    def test_judged_cases_are_used(self):
        loop = DefenseLoop([lambda a: None])
        feed(loop, hijacked())
        loop.judge(A, "sam", was_attack=True)
        (events, was_attack), = loop._cases
        assert was_attack and len(events) > 100
        assert improve(Rules(), seed=4, judged=loop._cases, **SMALL).rules

    def test_several_cores_give_the_same_answer(self):
        cases = [make_case(s, "office assistant", SLOW) for s in range(4)]
        arena = Arena(2)
        try:
            assert arena.score(Rules(), cases) == Arena().score(Rules(), cases)
        finally:
            arena.close()
