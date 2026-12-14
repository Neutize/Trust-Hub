"""python -m trusthub.defense: let the loop practice, and show the rules it ends up with."""

import argparse
import json
from dataclasses import asdict

from trusthub.defense.improve import improve
from trusthub.defense.watch import Rules


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m trusthub.defense", description=__doc__)
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--steps", type=int, default=3,
                        help="how many moves the attacker thinks ahead")
    parser.add_argument("--workers", type=int, default=1, help="processor cores to use")
    parser.add_argument("--seed", type=int, default=0)
    options = parser.parse_args()
    report = improve(Rules(), options.rounds, seed=options.seed, steps=options.steps,
                     workers=options.workers, show=lambda r: print(json.dumps(r), flush=True))
    print(json.dumps({**report.summary(), "rules": asdict(report.rules),
                      "still_missed": report.still_missed}, indent=1))


if __name__ == "__main__":
    main()
