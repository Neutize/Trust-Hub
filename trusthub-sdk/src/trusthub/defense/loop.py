"""Watch, stop, check that it stopped, ask a person, improve.

    loop = DefenseLoop(stop=[quarantine], stopped=lambda agent: not can_still_act(agent))
    loop.see("did:trusthub:acme:a1", "/finance/report-7")

It acts only on agents you run, through the functions you give it. It never touches another
system, and only a person can release an agent.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from collections import deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

from trusthub.defense.watch import DAY, Rules, Watcher

logger = logging.getLogger(__name__)

SWARM = 5  # this many agents entering one new area in a day is worth a look
KEPT_EVENTS = 20_000  # per agent, to learn from once a person has judged a case

Event = tuple[float, str, bool]


@dataclass(frozen=True)
class Incident:
    incident_id: str
    agent: str
    reason: str
    at: float
    contained: bool  # the check found that the agent can no longer act
    problem: str = ""  # what went wrong while stopping it
    judged_by: str = ""
    was_attack: bool | None = None  # None until a person says so


class DefenseLoop:
    """Runs the loop for many agents.

    Args:
        stop: Called in order with the agent's ID. Each shuts one thing off: the agent's
            checks, its key, or the process you started for it. All of them run, even if
            one fails.
        stopped: Returns True if the agent can no longer act. Without it, an incident is
            never reported as contained.
        warn: Called with each new or judged incident, such as to page a person.
        record: Called with a short text and a dict for your audit log.
    """

    def __init__(
        self,
        stop: Iterable[Callable[[str], object]],
        stopped: Callable[[str], bool] | None = None,
        warn: Callable[[Incident], object] | None = None,
        record: Callable[[str, dict], object] | None = None,
        rules: Rules | None = None,
    ) -> None:
        self.rules = rules or Rules()
        self._stop = list(stop)
        if not self._stop:
            raise ValueError("Give at least one way to stop an agent")
        self._stopped, self._warn, self._record = stopped, warn, record
        self._watchers: dict[str, Watcher] = {}
        self._events: dict[str, deque[Event]] = {}
        self._held: dict[str, Incident] = {}
        self._entered: dict[str, dict[str, float]] = {}
        self._cases: list[tuple[list[Event], bool]] = []
        self._lock = threading.RLock()

    def see(
        self, agent: str, place: str, refused: bool = False, at: float | None = None
    ) -> Incident | None:
        """Report one action. Returns the open incident if the agent is, or was just, stopped."""
        at = time.time() if at is None else at
        with self._lock:
            if agent in self._held:
                return self._held[agent]
            watcher = self._watchers.setdefault(agent, Watcher(self.rules))
            self._events.setdefault(agent, deque(maxlen=KEPT_EVENTS)).append((at, place, refused))
            reason = watcher.see(at, place, refused)
            if watcher.entered:
                self._look_for_swarm(watcher.entered, agent, at)
            return self._contain(agent, reason, at) if reason else None

    def _look_for_swarm(self, name: str, agent: str, at: float) -> None:
        """Several agents may each take too little to be noticed. A person is warned, and nobody
        is stopped, because a new project looks the same."""
        recent = {a: t for a, t in self._entered.get(name, {}).items() if at - t < DAY}
        warned = len(recent) >= SWARM
        recent[agent] = at
        self._entered[name] = recent
        if len(self._entered) > KEPT_EVENTS:
            self._entered = {n: a for n, a in self._entered.items() if at - max(a.values()) < DAY}
        if len(recent) >= SWARM and not warned:
            self._tell("several agents entered a new area", Incident(
                uuid.uuid4().hex, ", ".join(sorted(recent)),
                f"{len(recent)} agents used {name} for the first time within a day", at, False,
                "nobody was stopped"))

    def _contain(self, agent: str, reason: str, at: float) -> Incident:
        problems = []
        for stop in self._stop:
            try:
                stop(agent)
            except Exception as e:  # one broken switch must not keep the others from working
                problems.append(f"{getattr(stop, '__name__', 'stop')}: {type(e).__name__}")
        contained = False
        if self._stopped is None:
            problems.append("nothing checks that the agent stopped")
        else:
            try:
                contained = self._stopped(agent) is True
            except Exception as e:
                problems.append(f"check: {type(e).__name__}")
            if not contained:
                problems.append("the agent may still be able to act")
        incident = Incident(uuid.uuid4().hex, agent, reason, at, contained, "; ".join(problems))
        self._held[agent] = incident
        self._tell("agent stopped" if contained else "AGENT NOT CONTAINED", incident)
        return incident

    def judge(self, agent: str, person: str, was_attack: bool) -> Incident:
        """A person decides. The case becomes an example to learn from.

        This does not switch the agent back on: undo what ``stop`` did yourself, then report
        its actions again.
        """
        if not person.strip():
            raise ValueError("Name the person who decided")
        with self._lock:
            incident = replace(self._held.pop(agent), judged_by=person, was_attack=was_attack)
            self._cases.append((list(self._events.pop(agent, ())), was_attack))
            if was_attack:
                # What a hijacked agent did must not become its usual work
                self._watchers.pop(agent, None)
        self._tell("attack confirmed" if was_attack else "false alarm", incident)
        return incident

    @property
    def open_incidents(self) -> list[Incident]:
        with self._lock:
            return list(self._held.values())

    def improve(self, rounds: int = 20, seed: int = 0, workers: int = 1, ideas=None):
        """Look for better rules. They are used only if they do better on an unseen exam.

        Run this from time to time, not on every event. ``ideas`` can add an AI model: see
        ``improve.Ideas``. Returns an ``improve.Report``.
        """
        from trusthub.defense.improve import improve

        with self._lock:
            cases, before = list(self._cases), self.rules
        report = improve(before, rounds=rounds, seed=seed, judged=cases,
                         workers=workers, ideas=ideas)
        with self._lock:
            self.rules = report.rules
            for watcher in self._watchers.values():
                watcher.rules = report.rules
        self._note("rules improved" if report.rules != before else "rules kept", report.summary())
        return report

    def use_rules(self, rules: Rules, person: str) -> None:
        """Go back to earlier rules, or set your own."""
        with self._lock:
            self.rules = rules
            for watcher in self._watchers.values():
                watcher.rules = rules
        self._note("rules set", {"by": person, "rules": repr(rules)})

    def _tell(self, what: str, incident: Incident) -> None:
        self._note(what, {"agent": incident.agent, "reason": incident.reason,
                          "contained": incident.contained, "problem": incident.problem,
                          "judged_by": incident.judged_by})
        if self._warn:
            try:
                self._warn(incident)
            except Exception:
                logger.exception("Could not warn anyone about incident %s", incident.incident_id)

    def _note(self, what: str, details: dict) -> None:
        logger.warning("Defense loop: %s %s", what, details)
        if self._record:
            try:
                self._record(what, details)
            except Exception:
                logger.exception("Could not record: %s", what)
