"""An attacker and a defender that make each other better.

Each round, the attacker changes known attacks until some get through. It then changes those
again, several steps deep, so the defender prepares for attacks nobody has tried yet. The
defender looks for rules that catch them. New rules are kept only if they also do better on
practice cases that were not used to find them, catch no kind of attack less often there, and
raise few false alarms.

It needs no AI model. You can add one, of any maker, through ``ideas``: the model suggests
attacks and rules, and this code decides. A suggestion outside the limits is dropped, and one
within them must pass the same exam, so a wrong or manipulated model cannot weaken anything
that the exam covers.
"""

from __future__ import annotations

import logging
import random
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from typing import Any

from trusthub.defense.practice import (
    STYLES,
    Attack,
    Case,
    Event,
    Outcome,
    make_case,
    make_cases,
    run,
)
from trusthub.defense.watch import DAY, LIMITS, Rules

logger = logging.getLogger(__name__)

MAX_FALSE_ALARMS = 0.1  # per agent and week
MAX_IDEAS = 20  # of each kind, per round

# Gets what the loop knows, returns {"attacks": [...], "rules": [...]} as plain dicts
Ideas = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class Score:
    attacks: int
    caught: int
    false_alarms: int
    weeks: float
    caught_by_kind: dict[str, int] = field(default_factory=dict)

    @property
    def false_alarm_rate(self) -> float:
        return self.false_alarms / self.weeks if self.weeks else 0.0

    @property
    def cost(self) -> float:
        """Lower is better. A rule set that cries wolf gets switched off, so that costs more."""
        missed = (self.attacks - self.caught) / max(1, self.attacks)
        return missed + 0.5 * self.false_alarm_rate + 10 * max(
            0.0, self.false_alarm_rate - MAX_FALSE_ALARMS
        )

    def as_dict(self) -> dict:
        return {"attacks": self.attacks, "caught": self.caught, "false_alarms": self.false_alarms,
                "false_alarms_per_agent_per_week": round(self.false_alarm_rate, 3)}


@dataclass
class Report:
    before: Rules
    rules: Rules
    score_before: Score
    score: Score
    rounds: list[dict] = field(default_factory=list)
    still_missed: list[dict] = field(default_factory=list)  # known blind spots

    def summary(self) -> dict:
        return {"before": self.score_before.as_dict(), "after": self.score.as_dict(),
                "rules": repr(self.rules), "rounds": len(self.rounds),
                "practice_attacks_still_missed": len(self.still_missed)}


def _run(job: tuple[Rules, Case]) -> Outcome:
    return run(*job)


class Arena:
    """Scores rules on cases, on several processor cores if asked."""

    def __init__(self, workers: int = 1) -> None:
        self._pool = ProcessPoolExecutor(workers) if workers > 1 else None

    def outcomes(self, rules: Rules, cases: Sequence[Case]) -> list[Outcome]:
        jobs = [(rules, c) for c in cases]
        if self._pool:
            return list(self._pool.map(_run, jobs, chunksize=max(1, len(jobs) // 64)))
        return [_run(j) for j in jobs]

    def score(self, rules: Rules, cases: Sequence[Case]) -> Score:
        results = list(zip(cases, self.outcomes(rules, cases), strict=True))
        return Score(
            attacks=sum(c.attack_at is not None for c, _ in results),
            caught=sum(o.caught for _, o in results),
            false_alarms=sum(o.false_alarms for _, o in results),
            weeks=sum(o.honest_days for _, o in results) / 7,
            caught_by_kind=Counter(c.attack.kind for c, o in results if o.caught and c.attack),
        )

    def close(self) -> None:
        if self._pool:
            self._pool.shutdown()


def change(rules: Rules, rng: random.Random) -> Rules:
    """The same rules with one or two numbers moved, inside their limits."""
    moved = {}
    for name in rng.sample(list(LIMITS), rng.choice([1, 1, 2])):
        low, high = LIMITS[name]
        moved[name] = round(min(high, max(low, getattr(rules, name) * rng.uniform(0.6, 1.6))), 2)
    return replace(rules, **moved)


def judged_case(events: Sequence[Event], was_attack: bool) -> Case | None:
    """A case a person has judged, with times counted from its first day."""
    if not events:
        return None
    first = events[0][0] // DAY * DAY
    moved = tuple((at - first, place, refused) for at, place, refused in events)
    days = moved[-1][0] / DAY
    # Nobody knows the moment it was hijacked, so only an alarm near the end counts
    return Case(moved, max(0.0, moved[-1][0] - DAY) if was_attack else None, days, "judged")


def improve(
    rules: Rules,
    rounds: int = 20,
    tries: int = 12,
    seed: int = 0,
    judged: Sequence[tuple[Sequence[Event], bool]] = (),
    workers: int = 1,
    steps: int = 3,
    attacks: int = 60,
    honest: int = 60,
    show: Callable[[dict], object] | None = None,
    ideas: Ideas | None = None,
) -> Report:
    rng = random.Random(seed)
    arena = Arena(workers)
    try:
        real = [c for c in (judged_case(e, a) for e, a in judged) if c]
        training = make_cases(rng.randrange(2**31), attacks, honest) + real
        # Never used to look for rules, only to say no
        exam = make_cases(rng.randrange(2**31), attacks * 2, honest * 2)
        before = best = rules
        exam_before = exam_best = arena.score(best, exam)
        history = []
        for number in range(1, rounds + 1):
            training += _attack(rng, arena, best, training, attacks // 4, steps)
            suggested: list[Rules] = []
            if ideas:
                new_attacks, suggested = _ask(ideas, rng, best, exam_best, training, arena)
                training += new_attacks
            best_cost = arena.score(best, training).cost
            candidate, candidate_cost = best, best_cost
            for new in [*suggested, *[None] * tries]:
                new = new or change(candidate, rng)
                cost = arena.score(new, training).cost
                if cost < candidate_cost:
                    candidate, candidate_cost = new, cost
            kept = False
            if candidate != best:
                result = arena.score(candidate, exam)
                if (
                    result.cost < exam_best.cost
                    and all(result.caught_by_kind.get(kind, 0) >= caught
                            for kind, caught in exam_best.caught_by_kind.items())
                    and result.false_alarm_rate <= max(MAX_FALSE_ALARMS, exam_best.false_alarm_rate)
                ):
                    best, exam_best, kept = candidate, result, True
            history.append({"round": number, "kept": kept, "practice_attacks":
                            sum(c.attack_at is not None for c in training), **exam_best.as_dict()})
            if show:
                show(history[-1])
        return Report(before, best, exam_before, exam_best, history,
                      _missed(arena, best, training))
    finally:
        arena.close()


def _missed(arena: Arena, rules: Rules, cases: Sequence[Case]) -> list[dict]:
    return [c.describe() for c, o in zip(cases, arena.outcomes(rules, cases), strict=True)
            if c.attack_at is not None and not o.caught]


def _ask(
    ideas: Ideas,
    rng: random.Random,
    rules: Rules,
    score: Score,
    cases: Sequence[Case],
    arena: Arena,
) -> tuple[list[Case], list[Rules]]:
    """Ask the model for ideas. Anything unusable is dropped: practice goes on without it."""
    attacks: list[Case] = []
    better: list[Rules] = []
    try:
        answer = ideas({
            "rules": asdict(rules), "limits": LIMITS, "score": score.as_dict(),
            "missed": _missed(arena, rules, cases)[-MAX_IDEAS:], "styles": list(STYLES),
            "attack_example": {"style": "office assistant",
                               "attack": asdict(Attack("new area", 60, 100))},
        })
        given_attacks = list(answer.get("attacks", []))[:MAX_IDEAS]
        given_rules = list(answer.get("rules", []))[:MAX_IDEAS]
    except Exception:
        logger.exception("No ideas this round")
        return attacks, better
    for idea in given_attacks:
        try:
            if idea["style"] not in STYLES:
                raise ValueError("unknown style")
            attack = Attack(**idea["attack"])
            case = make_case(rng.randrange(2**31), idea["style"], attack)
        except (KeyError, TypeError, ValueError) as e:
            logger.info("Dropped an attack idea: %s", e)
            continue
        if case.attack_at is not None:
            attacks.append(case)
    for idea in given_rules:
        try:
            better.append(Rules(**idea))
        except (TypeError, ValueError) as e:
            logger.info("Dropped a rules idea: %s", e)
    return attacks, better


def _attack(
    rng: random.Random, arena: Arena, rules: Rules, cases: Sequence[Case], wanted: int, steps: int
) -> list[Case]:
    """Change attacks until some are missed, then change those again, ``steps`` deep."""
    known = [c for c in cases if c.attack]
    if steps < 1 or wanted < 1 or not known:
        return []
    tries = []
    for _ in range(wanted * 2):
        start = rng.choice(known)
        attack: Attack = start.attack.easier_to_miss(rng)  # type: ignore[union-attr]
        tries.append(make_case(rng.randrange(2**31), start.style, attack))
    tries = [c for c in tries if c.attack_at is not None]
    outcomes = arena.outcomes(rules, tries)
    missed = [c for c, o in zip(tries, outcomes, strict=True) if not o.caught][:wanted]
    # With nothing missed, go on from the harder attacks that were just caught
    deeper = _attack(rng, arena, rules, missed or tries, wanted // 2, steps - 1)
    return missed + deeper
