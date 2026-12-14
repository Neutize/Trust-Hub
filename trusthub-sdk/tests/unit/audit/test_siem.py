from __future__ import annotations

import json

import pytest

from trusthub.audit.siem import follow, ocsf_event


def entry(n, kind="check", **facts):
    return {"n": n, "at": "2026-12-14T10:00:00+00:00", "kind": kind, "hash": f"h{n}",
            "facts": {"agent": "did:a", "action": "read", "resource": "db:x",
                      "decision": "allow", **facts}}


@pytest.mark.parametrize("made,expected", [
    (entry(1), (2, 1, 1)),
    (entry(1, action="delete", decision="deny"), (4, 2, 3)),
    (entry(1, action="call", decision="needs_approval"), (99, 2, 1)),
    (entry(1, decision="quarantine"), (2, 2, 4)),
    (entry(1, "agent stopped"), (99, 1, 4))])
def test_one_event(made, expected):
    event = ocsf_event(made)
    assert (event["activity_id"], event["status_id"], event["severity_id"]) == expected
    assert event["type_uid"] == 600300 + expected[0] and event["time"] == 1797242400000
    assert json.loads(event["unmapped"]["facts"]) == made["facts"]


def test_it_never_empties_another_file(tmp_path):
    out = tmp_path / "other.txt"
    out.write_text("my only copy")
    with pytest.raises(ValueError, match="something else"):
        follow(lambda n: [entry(n + 1)], out)
    assert out.read_text() == "my only copy"


def test_it_says_when_older_entries_are_missing(tmp_path):
    said, out = [], tmp_path / "events.jsonl"
    out.write_text('{"class_uid":6003,"cat')  # a crash during the very first line
    record = [entry(8)]
    assert follow(lambda n: [e for e in record if e["n"] > n], out, said.append) == 1
    assert "starts at entry 8" in said[0] and out.read_text().count("\n") == 1


def test_it_continues_and_repairs_a_half_written_line(tmp_path):
    out, record = tmp_path / "events.jsonl", [entry(n) for n in range(1, 6)]
    fetch = lambda n: [e for e in record if e["n"] > n][:2]  # noqa: E731
    assert follow(fetch, out) == 5 and follow(fetch, out) == 0
    with out.open("a") as f:
        f.write('{"metadata": {"seq')
    record += [entry(6, reason="long " * 50_000), entry(7)]
    assert follow(fetch, out) == 2
    lines = [json.loads(line) for line in out.read_text().splitlines()]
    assert [x["metadata"]["sequence"] for x in lines] == list(range(1, 8))
    record[:] = [entry(12)]
    with pytest.raises(ValueError, match="gone"):
        follow(fetch, out)
