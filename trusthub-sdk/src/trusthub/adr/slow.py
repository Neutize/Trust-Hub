"""Slow, quiet misuse: an agent that leaves its usual work without ever being loud.

Uses the rules of ``trusthub.defense``, learned for each agent from its own past and saved in the
detector's database. The rules stay as shipped: they are improved by ``trusthub.defense``
offline, never by live traffic, so nobody can teach them to look away.
"""

from __future__ import annotations

import json
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Literal

from trusthub.adr.detector import BehaviorMonitor, one_at_a_time
from trusthub.adr.models import BehaviorEvent, ThreatAlert
from trusthub.constants import ResponseAction, ThreatSeverity, ThreatType
from trusthub.defense.watch import DAY, Swarm, Watcher

Mode = Literal["off", "warn", "stop"]
SAVE_SECONDS = 60.0  # a crash loses at most this much learning
MAX_IN_MEMORY = 50
MAX_AGENTS = 5_000


@dataclass
class _Watched:
    watcher: Watcher
    warned_day: int = -1
    saved_at: float = 0.0


class SlowMisuse:
    """Watches many agents.

    ``mode`` is what happens on an alarm. "warn" raises one alert a day for an agent. "stop" also
    quarantines it, until a person lets it go.
    """

    def __init__(self, monitor: BehaviorMonitor) -> None:
        self._conn, self._lock = monitor._conn, monitor._lock
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS slow_watchers (
                agent TEXT PRIMARY KEY, state TEXT NOT NULL, warned_day INTEGER NOT NULL,
                learned INTEGER NOT NULL, used REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS slow_config (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        self._conn.commit()
        self._watched: OrderedDict[str, _Watched] = OrderedDict()
        self._swarm = Swarm()

    @property
    def mode(self) -> Mode:
        with self._lock:
            row = self._conn.execute("SELECT value FROM slow_config WHERE key = 'mode'").fetchone()
        return row[0] if row else "warn"

    @mode.setter
    def mode(self, value: Mode) -> None:
        with self._lock:
            self._conn.execute("INSERT OR REPLACE INTO slow_config VALUES ('mode', ?)", (value,))
            self._conn.commit()

    @one_at_a_time
    def see(self, event: BehaviorEvent) -> ThreatAlert | None:
        """Learn from one event. Returns an alert if the agent no longer does its usual work."""
        mode = self.mode
        if mode == "off" or not event.resource:
            return None
        watched = self._get(event.identity_did)
        at = event.timestamp.timestamp()
        refused = event.details.get("refused_by") == "policy"
        reason = watched.watcher.see(at, event.resource, refused)
        alert = None
        entered = watched.watcher.entered
        agents = self._swarm.see(entered, event.identity_did, at) if entered else None
        if agents:
            # Nobody is stopped for this: a new project looks the same
            alert = self._alert(
                event, f"{agents} agents used {entered} for the first time within a day")
        if reason and mode == "stop":
            alert = self._alert(event, f"Not its usual work: {reason}", stop=True)
        elif reason and watched.warned_day != int(at // DAY):
            watched.warned_day = int(at // DAY)
            alert = self._alert(event, f"Not its usual work: {reason}")
        if alert or time.monotonic() - watched.saved_at >= SAVE_SECONDS:
            self._save(event.identity_did.lower(), watched)
        return alert

    @one_at_a_time
    def release(self, agent: str, was_attack: bool) -> None:
        """A person has looked at it. After an attack, the agent's work is learned again."""
        if was_attack:
            self._watched.pop(agent.lower(), None)
            self._conn.execute("DELETE FROM slow_watchers WHERE agent = ?", (agent.lower(),))
            self._conn.commit()
        else:
            watched = self._get(agent)
            watched.watcher.forgive()
            self._save(agent.lower(), watched)

    @one_at_a_time
    def save(self) -> None:
        """Save everything learned so far, before the database is closed."""
        for agent, watched in self._watched.items():
            self._save(agent, watched)

    @one_at_a_time
    def status(self) -> dict:
        self.save()
        total, learned = self._conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(learned), 0) FROM slow_watchers").fetchone()
        return {"mode": self.mode, "agents": total, "learned": learned}

    def _get(self, agent: str) -> _Watched:
        agent = agent.lower()  # quarantine does not tell upper from lower case either
        watched = self._watched.get(agent)
        if watched is None:
            row = self._conn.execute(
                "SELECT state, warned_day FROM slow_watchers WHERE agent = ?", (agent,)).fetchone()
            if row:
                watched = _Watched(Watcher.load(json.loads(row[0])), row[1], time.monotonic())
            else:
                watched = _Watched(Watcher())
            self._watched[agent] = watched
            if len(self._watched) > MAX_IN_MEMORY:
                self._save(*self._watched.popitem(last=False))
        self._watched.move_to_end(agent)
        return watched

    def _save(self, agent: str, watched: _Watched) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO slow_watchers VALUES (?, ?, ?, ?, ?)",
            (agent, json.dumps(watched.watcher.dump(), separators=(",", ":")),
             watched.warned_day, watched.watcher.learned, time.time()))
        self._conn.execute(
            "DELETE FROM slow_watchers WHERE agent IN"
            " (SELECT agent FROM slow_watchers ORDER BY used DESC LIMIT -1 OFFSET ?)",
            (MAX_AGENTS,))
        self._conn.commit()
        watched.saved_at = time.monotonic()

    @staticmethod
    def _alert(event: BehaviorEvent, description: str, stop: bool = False) -> ThreatAlert:
        return ThreatAlert(
            identity_did=event.identity_did,
            entity_type=event.entity_type,
            threat_type=ThreatType.ANOMALOUS_BEHAVIOR,
            severity=ThreatSeverity.HIGH if stop else ThreatSeverity.MEDIUM,
            confidence=0.7,
            description=description,
            evidence=[event.event_id],
            recommended_action=ResponseAction.QUARANTINE if stop else ResponseAction.ALERT,
        )
