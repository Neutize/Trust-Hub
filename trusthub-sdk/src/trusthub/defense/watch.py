"""Rules that notice when an agent leaves its usual work. Standard library only.

Three signals, each compared with the agent's own past:

* new places: things it never used before, most of all in areas it does not work in,
* volume: much more activity than its busiest time, over minutes or about an hour,
* refusals: many requests that the access rules refused.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from functools import lru_cache

DAY = 86_400.0
LEARN_DAYS = 3  # no alarms while the first days of work are learned
LEARN_EVENTS = 30
PROBATION_DAYS = 14  # how long new things in a newly used area keep counting as new
MAX_GROWTH = 1.25  # how fast "usual" may grow in a day, so it cannot be moved quietly
MAX_PLACES = 5_000  # remembered per area
MAX_ALL_PLACES = 20_000  # and per agent
MAX_AREAS = 2_000
SWARM = 5  # this many agents entering one new area in a day is worth a look
MAX_NEW_AREAS = 20_000

_LAST_PART = re.compile(r"[/:][^/:]*$")


def area(place: str) -> str:
    """``/finance/report-7`` is in ``/finance``, ``db:customers`` in ``db``."""
    return _LAST_PART.sub("", place) or place


@lru_cache(maxsize=10_000)
def _short(name: str) -> int:
    """Names are kept as 8 bytes: smaller, and the saved file does not list what was used."""
    return int.from_bytes(hashlib.sha256(name.encode("utf-8", "replace")).digest()[:8], "big")


@dataclass(frozen=True)
class Rules:
    """The numbers the loop may change, within ``LIMITS``. It cannot switch a signal off.

    The defaults are what ``benchmarks/defense_loop.py`` ended with on 14 December 2026.
    """

    memory_hours: float = 25.0  # after this time, a new place counts half
    new_min: float = 16.0
    new_factor: float = 1.7
    volume_min: float = 100.0
    burst_min: float = 44.0
    volume_factor: float = 3.0
    refused_max: float = 10.0

    def __post_init__(self) -> None:
        for name, (low, high) in LIMITS.items():
            value = getattr(self, name)
            if type(value) not in (int, float) or not low <= value <= high:
                raise ValueError(f"{name} must be between {low} and {high}")


LIMITS = {
    "memory_hours": (2.0, 168.0),
    "new_min": (3.0, 60.0),
    "new_factor": (1.0, 5.0),
    "volume_min": (20.0, 1_000.0),
    "burst_min": (20.0, 500.0),
    "volume_factor": (1.1, 8.0),
    "refused_max": (3.0, 40.0),
}


@dataclass
class _Area:
    first_day: int
    places: set[int] = field(default_factory=set)
    events: int = 0
    new: int = 0


class Watcher:
    """What one agent usually does, and whether this is still it."""

    def __init__(self, rules: Rules | None = None) -> None:
        self.rules = rules or Rules()
        self._areas: dict[int, _Area] = {}
        self._places = 0
        self._start_day: int | None = None
        self._day = 0
        self._last = 0.0
        self._events = 0
        self._new = self._volume = self._burst = self._refused = 0.0
        self._peak_new = self._peak_volume = self._peak_burst = 0.0  # today
        self._usual_new = self._usual_volume = self._usual_burst = 0.0  # days without an alarm
        self._alarm_today = False
        self.entered: str | None = None  # the area the last action opened for the first time

    @property
    def learned(self) -> bool:
        """Whether it has seen enough to raise alarms."""
        days = self._day - self._start_day if self._start_day is not None else 0
        return days >= LEARN_DAYS and self._events >= LEARN_EVENTS

    def forgive(self) -> None:
        """A person found nothing wrong. What the agent did counts as its usual work."""
        self._new = self._volume = self._burst = self._refused = 0.0
        self._alarm_today = False

    def dump(self) -> dict:
        """Everything it has learned, as plain JSON types."""
        return {
            "numbers": {name: getattr(self, name) for name in _NUMBERS},
            "areas": {str(k): [a.first_day, a.events, a.new, sorted(a.places)]
                      for k, a in self._areas.items()},
        }

    @classmethod
    def load(cls, data: dict, rules: Rules | None = None) -> Watcher:
        watcher = cls(rules)
        for name in _NUMBERS:
            setattr(watcher, name, data["numbers"][name])
        for key, (first_day, events, new, places) in data["areas"].items():
            watcher._areas[int(key)] = _Area(first_day, set(places), events, new)
            watcher._places += len(places)
        return watcher

    def see(self, at: float, place: str, refused: bool = False) -> str | None:
        """Record one action. Returns why it is suspicious, or None."""
        rules = self.rules
        day = int(at // DAY)
        if self._start_day is None:
            self._start_day, self._day, self._last = day, day, at
        if day != self._day:
            self._close_day(day)
        hours = max(0.0, at - self._last) / 3600
        self._last = max(at, self._last)
        self._events += 1
        self._new = self._new * 0.5 ** (hours / rules.memory_hours) + self._newness(place, day)
        self._volume = self._volume * 0.5 ** (hours * 3) + 1  # halves in 20 minutes
        self._burst = self._burst * 0.5 ** (hours * 30) + 1  # halves in 2 minutes
        self._refused = self._refused * 0.5 ** (hours / 6) + refused
        if day > self._start_day:  # on the first day everything is new
            self._peak_new = max(self._peak_new, self._new)
        self._peak_volume = max(self._peak_volume, self._volume)
        self._peak_burst = max(self._peak_burst, self._burst)

        if not self.learned:
            self.entered = None
            return None
        reason = None
        if self._new > rules.new_min + rules.new_factor * self._usual_new:
            reason = f"used about {self._new:.0f} things it never used before"
        elif self._volume > rules.volume_min + rules.volume_factor * self._usual_volume:
            reason = "far more activity than its busiest time"
        elif self._burst > rules.burst_min + rules.volume_factor * self._usual_burst:
            reason = "a sudden burst of activity"
        elif self._refused > rules.refused_max:
            reason = f"about {self._refused:.0f} refused requests"
        self._alarm_today = self._alarm_today or reason is not None
        return reason

    def _newness(self, place: str, day: int) -> float:
        name = area(place)
        key, place_key = _short(name), _short(place)
        known = self._areas.get(key)
        self.entered = name if known is None else None
        if known is None:
            if len(self._areas) >= MAX_AREAS:
                return 1.0
            known = self._areas[key] = _Area(day)
        known.events += 1
        if place_key in known.places:
            return 0.0
        known.new += 1
        if len(known.places) < MAX_PLACES and self._places < MAX_ALL_PLACES:
            known.places.add(place_key)
            self._places += 1
        learned_at_start = known.first_day - (self._start_day or 0) < LEARN_DAYS
        if not learned_at_start and day - known.first_day < PROBATION_DAYS:
            return 1.0
        if known.first_day == day:
            return 1.0
        # Work that opens a new record each time, such as support cases, is not suspicious
        return 1.0 - known.new / known.events

    def _close_day(self, day: int) -> None:
        if not self._alarm_today:
            learning = self._day - (self._start_day or 0) < LEARN_DAYS
            for usual, peak in (
                ("_usual_new", self._peak_new),
                ("_usual_volume", self._peak_volume),
                ("_usual_burst", self._peak_burst),
            ):
                before = getattr(self, usual)
                most = peak if learning else max(before * MAX_GROWTH, before + 1)
                setattr(self, usual, max(before, min(peak, most)))
        if self._day == self._start_day:
            self._new = 0.0  # everything was new on the first day, which says nothing
        self._day = day
        self._peak_new = self._peak_volume = self._peak_burst = 0.0
        self._alarm_today = False


_NUMBERS = (
    "_start_day", "_day", "_last", "_events", "_new", "_volume", "_burst", "_refused",
    "_peak_new", "_peak_volume", "_peak_burst", "_usual_new", "_usual_volume", "_usual_burst",
    "_alarm_today",
)


class Swarm:
    """Several agents may each take too little to be noticed."""

    def __init__(self) -> None:
        self._entered: dict[str, dict[str, float]] = {}

    def see(self, name: str, agent: str, at: float) -> int:
        """An agent used an area for the first time. How many did within a day, or 0.

        Only the agent that makes it ``SWARM`` gets an answer, so one swarm is one warning.
        """
        recent = {a: t for a, t in self._entered.get(name, {}).items() if at - t < DAY}
        warned = len(recent) >= SWARM
        recent[agent] = at
        self._entered[name] = recent
        if len(self._entered) > MAX_NEW_AREAS:
            self._entered = {n: a for n, a in self._entered.items() if at - max(a.values()) < DAY}
            while len(self._entered) > MAX_NEW_AREAS // 2:
                self._entered.pop(next(iter(self._entered)))
        return len(recent) if len(recent) >= SWARM and not warned else 0

    def agents(self, name: str) -> list[str]:
        return sorted(self._entered.get(name, ()))
