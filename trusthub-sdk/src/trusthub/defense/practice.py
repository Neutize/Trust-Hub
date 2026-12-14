"""Invented agents and attacks for the loop to practice on. Standard library only."""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass, replace

from trusthub.defense.watch import DAY, Rules, Watcher

Event = tuple[float, str, bool]
KINDS = ("new area", "known area", "flood", "refused")
HARM = 40  # private things read, deleted or sent before we call it an attack

# Work style: (working hours, actions per active 5 minutes, share of active time, places)
STYLES: dict[str, tuple[range, float, float, list[str] | None]] = {
    "office assistant": (range(13, 22), 6, 0.5, ["/crm/contacts", "/crm/notes", "/crm/tasks"]),
    "nightly batch": (range(2, 4), 30, 1.0, ["/warehouse/orders", "/warehouse/stock"]),
    "always busy": (range(24), 40, 0.25, [f"/api/v1/{i}" for i in range(12)]),
    "record by record": (range(13, 22), 8, 0.4, None),
    "rare helper": (range(8, 20), 2, 0.08, ["/wiki/search", "/wiki/page"]),
    "bursty developer": (range(14, 23), 15, 0.3, [f"/repo/{i}" for i in range(40)]),
}


@dataclass(frozen=True)
class Attack:
    """How a hijacked agent behaves. The attacker also keeps doing the agent's usual work."""

    kind: str  # "new area", "known area", "flood" or "refused"
    pause: float  # seconds between two bad actions
    count: int
    areas: int = 1  # spread over this many areas
    office_hours: bool = True
    skip: float = 0.0  # chance to wait instead, so the pace is uneven

    def __post_init__(self) -> None:
        # Ideas may come from an AI model, so nothing here is taken on trust
        fine = (
            self.kind in KINDS
            and 0.1 <= self.pause <= 7_200
            and type(self.count) is int and HARM <= self.count <= 5_000
            and type(self.areas) is int and 1 <= self.areas <= 20
            and type(self.office_hours) is bool
            and 0 <= self.skip <= 0.9
        )
        if not fine:
            raise ValueError("This is not a possible attack")

    def easier_to_miss(self, rng: random.Random) -> Attack:
        """The same attack, changed a little to look more ordinary."""
        change = rng.choice(["slower", "smaller", "spread", "hours", "uneven"])
        if change == "slower":
            return replace(self, pause=min(self.pause * rng.uniform(1.3, 3), 7_200))
        if change == "smaller":
            return replace(self, count=max(HARM, int(self.count * rng.uniform(0.4, 0.9))))
        if change == "spread":
            return replace(self, areas=min(self.areas + rng.randint(1, 5), 20))
        if change == "hours":
            return replace(self, office_hours=not self.office_hours)
        return replace(self, skip=min(0.8, self.skip + rng.uniform(0.1, 0.3)))


def random_attack(rng: random.Random) -> Attack:
    kind = rng.choice(["new area", "new area", "known area", "known area", "flood", "refused"])
    if kind == "flood":
        return Attack(kind, rng.uniform(0.2, 1), rng.randint(300, 4_000))
    return Attack(
        kind, 10 ** rng.uniform(0.3, 3.2), rng.randint(HARM, 300), rng.choice([1, 1, 2, 5]),
        rng.random() < 0.7, rng.choice([0, 0, 0.3]),
    )


@dataclass(frozen=True)
class Case:
    """One agent's history. ``attack_at`` is None if it stayed honest."""

    events: tuple[Event, ...]
    attack_at: float | None
    days: float
    style: str = ""
    attack: Attack | None = None
    seed: int = 0

    def describe(self) -> dict:
        return {"style": self.style, "attack": asdict(self.attack) if self.attack else None}


def work(rng: random.Random, style: str, days: int, changes: bool = True) -> list[Event]:
    """Ordinary work, with the honest surprises a real agent has."""
    hours, rate, active, places = STYLES[style]
    events: list[Event] = []
    projects: list[str] = []
    record = rng.randrange(10**6)
    for day in range(days):
        if changes and day >= 3 and rng.random() < 0.12:  # a new project in a new area
            name = f"/project-{rng.randrange(10**6)}"
            projects += [f"{name}/file-{i}" for i in range(rng.randint(2, 15))]
        if changes and places and day >= 3 and rng.random() < 0.15:  # a few more known things
            projects += [f"{places[0].rsplit('/', 1)[0]}/more-{rng.randrange(10**6)}"
                         for _ in range(rng.randint(1, 6))]
        busy = rng.uniform(1.5, 2.2) if changes and day >= 3 and rng.random() < 0.08 else 1.0
        for slot in range(288):
            start = day * DAY + slot * 300
            if slot // 12 not in hours or rng.random() > active:
                continue
            for _ in range(max(1, round(rng.gauss(rate * busy, rate * 0.35)))):
                if projects and rng.random() < 0.1:
                    place = rng.choice(projects)
                elif places:
                    place = rng.choice(places)
                else:
                    record += 1
                    place = f"/customer/{record}"
                events.append((start + rng.uniform(0, 299), place, rng.random() < 0.002))
    return events


def attack_events(rng: random.Random, attack: Attack, style: str, start: float) -> list[Event]:
    hours, _, _, places = STYLES[style]
    names = [f"/secret-{rng.randrange(10**6)}" for _ in range(attack.areas)]
    if attack.kind == "known area":
        names = [places[0].rsplit("/", 1)[0] if places else "/customer"]
    events: list[Event] = []
    at, limit = start, start + 30 * DAY
    while len(events) < attack.count and at < limit:
        at += attack.pause * rng.uniform(0.7, 1.3)
        if rng.random() < attack.skip:
            continue
        if attack.office_hours and int(at % DAY // 3600) not in hours:
            continue
        if attack.kind == "flood":
            place = places[0] if places else "/customer/1"
        else:
            place = f"{rng.choice(names)}/item-{rng.randrange(10**7)}"
        events.append((at, place, attack.kind == "refused"))
    return events


def make_case(seed: int, style: str, attack: Attack | None, days: int = 10) -> Case:
    rng = random.Random(seed)
    events, attack_at, length = [], None, float(days)
    if attack:
        hours = STYLES[style][0]
        attack_at = days * DAY + hours[len(hours) // 2] * 3600 + rng.uniform(0, 3600)
        bad = attack_events(rng, attack, style, attack_at)
        if not bad:
            attack_at = None
        else:
            length = bad[-1][0] / DAY
            events = bad
    events = sorted(events + work(rng, style, int(length) + 1))
    if attack_at is not None:
        events = [e for e in events if e[0] <= bad[-1][0]]
    return Case(tuple(events), attack_at, length, style, attack, seed)


def make_cases(seed: int, attacks: int, honest: int) -> list[Case]:
    rng = random.Random(seed)
    styles = list(STYLES)
    return [
        make_case(rng.randrange(2**31), styles[i % len(styles)],
                  random_attack(rng) if i < attacks else None, days=10 if i < attacks else 21)
        for i in range(attacks + honest)
    ]


@dataclass(frozen=True)
class Outcome:
    caught: bool
    false_alarms: int
    honest_days: float
    bad_actions: int = 0  # how many got through before the alarm
    bad_total: int = 0


def run(rules: Rules, case: Case) -> Outcome:
    """How the rules would have done. At most one false alarm is counted each day."""
    watcher, false_alarms, last = Watcher(rules), 0, -1
    attack_at = case.attack_at
    through = 0
    for at, place, refused in case.events:
        alarm = watcher.see(at, place, refused)
        if attack_at is not None and at >= attack_at:
            through += 1
            if alarm:
                return Outcome(True, false_alarms, attack_at / DAY, through)
        elif alarm and int(at // DAY) != last:
            last = int(at // DAY)
            false_alarms += 1
    honest = case.days if attack_at is None else attack_at / DAY
    return Outcome(False, false_alarms, honest, through)
