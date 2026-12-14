"""The decision record: every way to change it has to show."""

from __future__ import annotations

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace

import pytest
from typer.testing import CliRunner

from trusthub.audit import decisions
from trusthub.audit.decisions import DecisionLog, verify_lines
from trusthub.cli.main import app
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import LedgerIntegrityError

SIGNER = PQCSigner()
KEYS, OTHER = SIGNER.generate_keypair(), SIGNER.generate_keypair()


def make(path=":memory:", keys=KEYS, name="acme", **more) -> DecisionLog:
    return DecisionLog(path, name, lambda m: SIGNER.sign(m, keys.secret_key), keys.public_key, **more)


def filled(n=5, **more) -> DecisionLog:
    log = make(**more)
    for i in range(n):
        log.add("check", agent=f"a{i % 2}", resource=f"/crm/{i}", decision="allow")
    return log


def key(keys=KEYS) -> str:
    import base64
    return base64.b64encode(keys.public_key).decode()


def test_a_genuine_record_passes():
    report = verify_lines(filled().lines(), key())
    assert (report.log, report.first, report.last) == ("acme", 1, 5)


def test_an_empty_record_passes():
    assert verify_lines(make().lines()).last == 0
    assert make().receipt() is None


@pytest.mark.parametrize("change", [
    lambda lines: lines[:2] + lines[3:],  # one taken out
    lambda lines: lines[:2] + [lines[3], lines[2]] + lines[4:],  # two swapped
    lambda lines: lines[:3] + [lines[2]] + lines[3:],  # one twice
    lambda lines: [l.replace("/crm/2", "/crm/9") for l in lines],  # what was used
    lambda lines: [l.replace('"kind": "check"', '"kind": "other"', 1) for l in lines],
    lambda lines: [l.replace('"at": "20', '"at": "19', 1) for l in lines],  # when
    lambda lines: lines[:-1],  # no seal
    lambda lines: lines[:-2] + lines[-1:],  # the end is gone, the seal is not
    lambda lines: lines + [lines[-2]],  # added after the seal
    lambda lines: lines[1:],  # no header
    lambda lines: [lines[0].replace('"start": 0', '"start": 2')] + lines[3:],  # the beginning is gone
    lambda lines: [lines[0].replace("acme", "other")] + lines[1:],
    lambda lines: ["[]"] + lines[1:],
    lambda lines: ["not json"],
    lambda lines: [],
])
def test_every_change_shows(change):
    with pytest.raises(LedgerIntegrityError):
        verify_lines(change(list(filled().lines())), key())


def test_an_attacker_without_the_key_cannot_rewrite_it():
    """The whole chain is made again, but only the gateway can sign it."""
    with pytest.raises(LedgerIntegrityError, match="another key"):
        verify_lines(filled(keys=OTHER).lines(), key())
    forged = list(filled(keys=OTHER).lines())
    seal = json.loads(forged[-1])["seal"]
    forged[-1] = json.dumps({"seal": {**seal, "public_key": key()}})
    with pytest.raises(LedgerIntegrityError, match="not genuine"):
        verify_lines(forged, key())


def test_a_receipt_shows_a_cut_off_end_and_a_rewrite_with_the_real_key():
    log = filled()
    receipt = log.receipt()
    log.add("check", agent="a9", decision="deny")
    assert verify_lines(log.lines(), key(), [receipt]).last == 6
    shorter, rewritten = filled(3), filled(7)
    assert verify_lines(shorter.lines(), key()).last == 3  # without the receipt it looks fine
    with pytest.raises(LedgerIntegrityError, match="before your receipt 5"):
        verify_lines(shorter.lines(), key(), [receipt])
    with pytest.raises(LedgerIntegrityError, match="not the one your receipt"):
        verify_lines(rewritten.lines(), key(), [receipt])
    with pytest.raises(LedgerIntegrityError, match="not genuine"):
        verify_lines(log.lines(), key(), [replace(receipt, hash="0" * 64)])


def test_changing_the_file_on_disk_shows(tmp_path):
    log = filled(path=tmp_path / "d.db")
    log.close()
    with sqlite3.connect(tmp_path / "d.db") as db:
        db.execute("UPDATE entries SET facts = replace(facts, 'allow', 'deny') WHERE n = 3")
    with pytest.raises(LedgerIntegrityError, match="Entry 3 was changed"):
        verify_lines(make(tmp_path / "d.db").lines(), key())


def test_it_goes_on_after_a_restart(tmp_path):
    for _ in range(3):
        log = filled(4, path=tmp_path / "d.db")
        log.close()
    assert verify_lines(make(tmp_path / "d.db").lines(), key()).last == 12


def test_seals_are_written_while_working(monkeypatch):
    log = filled(250)
    sealed = [r[0] for r in log._conn.execute("SELECT n FROM seals ORDER BY n")]
    assert sealed == [100, 200]
    log.add("rule saved", seal=True, name="x")
    assert log._conn.execute("SELECT MAX(n) FROM seals").fetchone() == (251,)


def test_old_entries_are_dropped_and_the_rest_still_checks(monkeypatch):
    monkeypatch.setattr(decisions, "_PAGE", 5)
    report = verify_lines(filled(100, keep=50).lines(), key())
    assert report.last == 100 and 40 < report.last - report.first < 60


def test_threads_do_not_break_the_chain():
    log = make()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda i: log.add("check", agent=str(i)), range(400)))
    assert verify_lines(log.lines(), key()).last == 400


def test_reading_back():
    log = filled(5)
    assert [e["n"] for e in log.entries(limit=2)] == [5, 4]
    assert [e["n"] for e in log.entries(before=3)] == [2, 1]
    assert [e["n"] for e in log.entries(agent="a1")] == [4, 2]


def test_the_command(tmp_path):
    log, run = filled(), CliRunner()
    (tmp_path / "r.json").write_text(json.dumps(asdict(log.receipt())), encoding="utf-8")
    (tmp_path / "d.jsonl").write_text("".join(log.lines()), encoding="utf-8")
    command = ["decisions", str(tmp_path / "d.jsonl"), "--key", key(),
               "--receipt", str(tmp_path / "r.json")]
    good = run.invoke(app, command)
    assert good.exit_code == 0 and "Genuine: entries 1 to 5" in good.output
    (tmp_path / "d.jsonl").write_text("".join(filled(3).lines()), encoding="utf-8")
    bad = run.invoke(app, command)
    assert bad.exit_code == 1 and "NOT GENUINE" in bad.output
