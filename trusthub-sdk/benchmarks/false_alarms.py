"""How often does threat detection cry wolf, and how fast does it notice a takeover?

Simulates agents doing ordinary work for two weeks with several work styles, then takes
half of them over. Time is simulated; the detector is the real one with default settings.

    python benchmarks/false_alarms.py --agents 108 --out false_alarms.json
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from trusthub.adr import detector, models, responder
from trusthub.adr.detector import BehaviorMonitor
from trusthub.adr.models import BehaviorEvent
from trusthub.adr.responder import IncidentResponder
from trusthub.adr.slow import SlowMisuse
from trusthub.constants import BehaviorEventType, EntityType


class SimulatedTime(datetime):
    current = datetime(2026, 11, 2, 0, 0, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):
        return cls.current


# Work style: (working hours, events per 5 minutes, chance a 5-minute slot is active, resources)
STYLES = {
    "office assistant": (range(13, 22), 6, 0.5, [f"/crm/{x}" for x in ("contacts", "notes", "tasks")]),
    "nightly batch": (range(2, 4), 60, 1.0, ["/warehouse/orders", "/warehouse/stock"]),
    "always busy": (range(24), 120, 0.25, [f"/api/v1/{i}" for i in range(12)]),
    "record by record": (range(13, 22), 15, 0.4, None),  # a new customer record every time
    "rare helper": (range(8, 20), 2, 0.08, ["/wiki/search", "/wiki/page"]),
    "bursty developer": (range(14, 23), 25, 0.3, [f"/repo/{i}" for i in range(40)]),
}
TAKEOVERS = {
    "bulk export": lambda i: (f"/payroll/{i}", "export"),
    "slow snooping": lambda i: (f"/finance/report-{i}", "read"),
    "flood": lambda i: ("/crm/contacts", "read"),
}


START = SimulatedTime.current


def simulate(n: int, days: int, slow: bool) -> dict:
    """One agent: ``days`` of ordinary work, then a takeover for half of them."""
    for module in (detector, models, responder):
        module.datetime = SimulatedTime
    rng = random.Random(20261213 + n)
    style = list(STYLES)[n % len(STYLES)]
    hours, rate, active, resources = STYLES[style]
    did = f"did:trusthub:sim:{n}"
    costs, alerts, events, takeover = [], [], 0, None

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        monitor = BehaviorMonitor(path=Path(temp) / "agent.db")
        monitor._conn.execute("PRAGMA synchronous=OFF")  # speed only
        respond = IncidentResponder(monitor, slow=SlowMisuse(monitor) if slow else None)

        def act(at: datetime, resource: str, action: str):
            SimulatedTime.current = at
            event = BehaviorEvent(
                identity_did=did, entity_type=EntityType.AGENT,
                event_type=BehaviorEventType.API_CALL, resource=resource,
                details={"action": action}, timestamp=at,
            )
            began = time.perf_counter()
            incident = respond.observe(event)
            costs.append((time.perf_counter() - began) * 1000)
            return incident

        for slot in range(days * 288):
            slot_start = START + timedelta(minutes=5 * slot)
            if slot_start.hour not in hours or rng.random() > active:
                continue
            count = max(1, round(rng.gauss(rate, rate * 0.35)))
            for offset in sorted(rng.uniform(0, 299) for _ in range(count)):
                events += 1
                resource = rng.choice(resources) if resources else f"/customer/{n}-{events}"
                incident = act(slot_start + timedelta(seconds=offset), resource,
                               "write" if rng.random() < 0.1 else "read")
                if incident:
                    alerts.append(incident.alert.threat_type.value)
        quarantined = monitor.is_quarantined(did)

        if n % 4 >= 2:  # half of them, taken over during their own working hours
            # 36 agents cover every work style with every kind of takeover
            name = list(TAKEOVERS)[n // 12 % len(TAKEOVERS)]
            pause = {"bulk export": 2, "slow snooping": 60, "flood": 0.5}[name]
            begin = START + timedelta(days=days, hours=hours[len(hours) // 2])
            noticed = next(
                (i + 1 for i in range(600 if name == "flood" else 100)
                 if act(begin + timedelta(seconds=i * pause), *TAKEOVERS[name](i))), None)
            takeover = (name, noticed)
        monitor.close()
    return {"style": style, "events": events, "alerts": alerts, "quarantined": quarantined,
            "takeover": takeover, "median_ms": statistics.median(costs)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--agents", type=int, default=108)
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--out", type=Path, default=Path("false_alarms.json"))
    parser.add_argument("--without-slow", action="store_true", help="as before December 14, 2026")
    options = parser.parse_args()
    agents = []
    with ProcessPoolExecutor(options.workers) as pool:
        for agent in pool.map(simulate, range(options.agents), [options.days] * options.agents,
                              [not options.without_slow] * options.agents):
            agents.append(agent)
            print(len(agents), agent["style"], agent["alerts"], agent["takeover"], flush=True)

    alerts = [(a["style"], kind) for a in agents for kind in a["alerts"]]
    caught = {
        name: [(a["style"], a["takeover"][1]) for a in agents if a["takeover"] and a["takeover"][0] == name]
        for name in TAKEOVERS
    }
    result = {
        "date": time.strftime("%Y-%m-%d"),
        "agents": options.agents, "days": options.days, "normal_events": sum(a["events"] for a in agents),
        "false_alarms": len(alerts),
        "false_alarms_per_agent_per_week": round(len(alerts) / (options.agents * options.days) * 7, 3),
        "false_alarms_by_work_style": {s: sum(a[0] == s for a in alerts) for s in STYLES},
        "false_alarm_types": {t: sum(a[1] == t for a in alerts) for t in {a[1] for a in alerts}},
        "honest_agents_wrongly_quarantined": sum(a["quarantined"] for a in agents),
        "takeovers": {
            name: {
                "total": len(results), "noticed": sum(s is not None for _, s in results),
                "median_actions_before_notice": statistics.median(
                    [s for _, s in results if s is not None] or [0]),
                "missed_styles": sorted({style for style, s in results if s is None}),
            } for name, results in caught.items()
        },
        "detector_ms_median": round(statistics.median(a["median_ms"] for a in agents), 2),
    }
    options.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
