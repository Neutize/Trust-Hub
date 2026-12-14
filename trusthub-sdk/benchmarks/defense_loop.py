"""Can the defense loop find slow takeovers, and does practice make it better?

1. The loop practices against its own attacker.
2. Old and new rules face attacks and honest agents made after that, with other random seeds.
3. The same again for kinds of agent that were never part of practice.
4. The takeovers from ``false_alarms.py``, which our main detector was tested on.

    python benchmarks/defense_loop.py --rounds 30 --workers 8 --out defense_loop.json
"""

from __future__ import annotations

import argparse
import json
import random
import time
from dataclasses import asdict
from pathlib import Path

import false_alarms

from trusthub.defense import practice
from trusthub.defense.improve import Arena, improve
from trusthub.defense.practice import Case, make_cases
from trusthub.defense.watch import DAY, Rules

# Not used in practice. The first two open new areas as part of their job
NEW_STYLES = {
    "researcher": (range(8, 18), 4, 0.3, [f"/topic-{i // 8}/page-{i}" for i in range(240)]),
    "auditor": (range(9, 17), 6, 0.25, [f"/ledger-{i // 30}/entry-{i}" for i in range(900)]),
    "payments clerk": (range(13, 21), 5, 0.4, [f"/vendor/{i}" for i in range(400)]),
}


def published_takeovers(days: int = 14) -> list[Case]:
    """The agents and takeovers of ``false_alarms.py``, made by the same rules and seeds."""
    cases = []
    for n in range(108):
        rng = random.Random(20261213 + n)
        style = list(false_alarms.STYLES)[n % 6]
        hours, rate, active, resources = false_alarms.STYLES[style]
        events = []
        for slot in range(days * 288):
            if slot % 288 // 12 not in hours or rng.random() > active:
                continue
            count = max(1, round(rng.gauss(rate, rate * 0.35)))
            for offset in sorted(rng.uniform(0, 299) for _ in range(count)):
                resource = rng.choice(resources) if resources else f"/customer/{n}-{len(events)}"
                rng.random()  # read or write, which this detector does not use
                events.append((slot * 300 + offset, resource, False))
        attack_at, name = None, ""
        if n % 4 >= 2:
            name = list(false_alarms.TAKEOVERS)[n // 12 % 3]
            pause = {"bulk export": 2, "slow snooping": 60, "flood": 0.5}[name]
            attack_at = days * DAY + hours[len(hours) // 2] * 3600
            events += [(attack_at + i * pause, false_alarms.TAKEOVERS[name](i)[0], False)
                       for i in range(600 if name == "flood" else 100)]
        cases.append(Case(tuple(events), attack_at, float(days), name))
    return cases


def by_kind(arena: Arena, rules: Rules, cases: list[Case]) -> dict[str, str]:
    results: dict[str, list[bool]] = {}
    for case, outcome in zip(cases, arena.outcomes(rules, cases), strict=True):
        if case.attack_at is not None:
            kind = case.attack.kind if case.attack else case.style
            results.setdefault(kind, []).append(outcome.caught)
    return {kind: f"{sum(r)}/{len(r)}" for kind, r in sorted(results.items())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--rounds", type=int, default=30)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--cases", type=int, default=240, help="attacks, and as many honest agents")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", type=Path, default=Path("defense_loop.json"))
    options = parser.parse_args()

    began = time.time()
    report = improve(Rules(), rounds=options.rounds, seed=options.seed, workers=options.workers,
                     show=lambda r: print(r, flush=True))
    result = {"date": time.strftime("%Y-%m-%d"), "practice": report.summary(),
              "rules_after": asdict(report.rules), "practice_seconds": round(time.time() - began)}
    arena = Arena(options.workers)
    final = make_cases(987_000 + options.seed, options.cases, options.cases)
    practiced = dict(practice.STYLES)
    practice.STYLES.clear()
    practice.STYLES.update(NEW_STYLES)
    unseen = make_cases(654_000 + options.seed, options.cases, options.cases)
    practice.STYLES.clear()
    practice.STYLES.update(practiced)
    for name, cases in (("new attacks", final), ("agents never practiced on", unseen),
                        ("takeovers of false_alarms.py", published_takeovers())):
        result[name] = {
            label: {**arena.score(rules, cases).as_dict(),
                    "caught_by_kind": by_kind(arena, rules, cases)}
            for label, rules in (("before practice", report.before),
                                 ("after practice", report.rules))
        }
        result[name]["median bad actions before the alarm"] = _median(arena, report.rules, cases)
    arena.close()
    options.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))


def _median(arena: Arena, rules: Rules, cases: list[Case]) -> int:
    through = sorted(o.bad_actions for o in arena.outcomes(rules, cases) if o.caught)
    return through[len(through) // 2] if through else 0


if __name__ == "__main__":
    main()
