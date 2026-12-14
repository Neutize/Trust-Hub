"""Copies the decision record to a file that security systems can read.

One OCSF event on each line. CrowdStrike Falcon Next-Gen SIEM, Splunk, Microsoft Sentinel and
others can collect such a file with their own collector, also on a network without internet.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from trusthub._version import __version__

OCSF_VERSION = "1.3.0"
_READ = ("read", "search", "fetch", "list", "get")
_WRITE = {"create": 1, "update": 3, "write": 3, "edit": 3, "delete": 4, "drop": 4}
# What a security team should look at
_ALERTS = ("agent stopped",)


def ocsf_event(entry: dict, log: str = "") -> dict:
    """One entry as an OCSF "API Activity" event."""
    facts, kind = entry["facts"], entry["kind"]
    check = kind == "check"
    decision = facts.get("decision", "")
    operation = str(facts.get("action") or kind) if check else kind
    activity = 2 if operation in _READ else _WRITE.get(operation, 99)
    allowed = decision in ("allow", "modify") if check else True
    if decision == "quarantine" or kind in _ALERTS:
        severity = 4
    elif not allowed and decision != "needs_approval":
        severity = 3
    else:
        severity = 1
    event = {
        "class_uid": 6003, "category_uid": 6, "activity_id": activity,
        "type_uid": 600300 + activity, "severity_id": severity,
        "time": int(datetime.fromisoformat(entry["at"]).timestamp() * 1000),
        "status_id": 1 if allowed else 2,
        "message": str(facts.get("reason") or kind),
        "actor": {"user": {"uid": str(facts.get("agent") or facts.get("person") or "unknown")}},
        "api": {"operation": operation},
        "src_endpoint": {"name": "trusthub-gateway"},
        "metadata": {
            "version": OCSF_VERSION, "uid": entry["hash"], "sequence": entry["n"],
            "log_name": log or "decisions",
            "product": {"name": "Universal Trust Hub", "vendor_name": "IGNITE9",
                        "version": __version__},
        },
        # Everything, to compare with the signed record
        "unmapped": {"kind": kind, "facts": json.dumps(facts, sort_keys=True)},
    }
    if activity == 99:
        event["activity_name"] = operation
    if facts.get("resource"):
        event["resources"] = [{"name": str(facts["resource"])}]
    return event


def follow(fetch: Callable[[int], list[dict]], out: Path,
           warn: Callable[[str], None] = lambda text: None) -> int:
    """Append what is new since the last time. Returns how many events were written.

    ``fetch(n)`` gives the next entries after number n, oldest first. The last written number is
    read from the file itself, so a crash can neither skip an entry nor write one twice.
    """
    last = _last_written(out)
    written = 0
    while entries := fetch(last):
        if entries[0]["n"] != last + 1 and last:
            gone = f"{last + 1} to {entries[0]['n'] - 1}"
            raise ValueError(f"Entries {gone} are gone from the record")
        if not last and entries[0]["n"] > 1:
            warn(f"The record starts at entry {entries[0]['n']}. Older ones were dropped before.")
        with out.open("a", encoding="utf-8", newline="\n") as f:
            for entry in entries:
                f.write(json.dumps(ocsf_event(entry), separators=(",", ":")) + "\n")
            f.flush()
            os.fsync(f.fileno())
        last = entries[-1]["n"]
        written += len(entries)
    return written


def _ours(text: bytes) -> bool:
    start = b'{"class_uid":6003,'
    return text.startswith(start) or start.startswith(text)


def _last_written(out: Path) -> int:
    """The number of the last whole line. Removes a half-written line after it."""
    if not out.exists():
        return 0
    with out.open("rb+") as f:
        size = f.seek(0, os.SEEK_END)
        tail = b""
        at = size
        while at > 0 and tail.count(b"\n") < 2:
            step = min(65_536, at)
            at -= step
            f.seek(at)
            tail = f.read(step) + tail
        if size and b"\n" not in tail and not _ours(tail):
            raise ValueError(f"{out} holds something else. Give a new file")
        whole = tail[:tail.rfind(b"\n") + 1]
        f.truncate(size - len(tail) + len(whole))
    lines = whole.splitlines()
    return int(json.loads(lines[-1])["metadata"]["sequence"]) if lines else 0
