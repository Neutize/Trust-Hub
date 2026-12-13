"""Attacks on the claims in CHALLENGE.md that outside reviewers and we have tried."""

import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from trusthub.constants import GENESIS_HASH, LedgerEntryType
from trusthub.exceptions import LedgerIntegrityError
from trusthub.vault import FieldNameResolver, PatternResolver, verify_vault_audit


def _rewrite(path, change):
    """Edit the ledger as someone who can write the file but has no key, with every hash redone."""
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        rows = [dict(r) for r in db.execute("SELECT * FROM ledger_entries ORDER BY sequence")]
        rows = change(rows)
        db.execute("DELETE FROM ledger_entries")
        previous = GENESIS_HASH
        for number, row in enumerate(rows, 1):
            payload_hash = hashlib.sha3_256(row["payload_json"].encode()).hexdigest()
            row.update(sequence=number, previous_hash=previous, payload_hash=payload_hash)
            covered = ("entry_id", "entry_type", "timestamp", "issuer_did", "subject_did",
                       "payload_hash")
            facts = json.dumps({k: row[k] for k in covered}, sort_keys=True, separators=(",", ":"))
            row["entry_hash"] = previous = hashlib.sha3_256(
                previous.encode() + facts.encode()).hexdigest()
            db.execute(
                f"INSERT INTO ledger_entries ({','.join(row)}) VALUES ({','.join('?' * len(row))})",
                list(row.values()))


def _swap(rows):
    rows[1], rows[2] = rows[2], rows[1]
    return rows


CHANGES = {
    "swapped": _swap,
    "reversed": lambda rows: rows[::-1],
    "removed from the middle": lambda rows: rows[:1] + rows[2:],
    "copied": lambda rows: [*rows, {**rows[1], "entry_id": "copy"}],
    "new date": lambda rows: [{**rows[0], "timestamp": "2020-01-01T00:00:00+00:00"}, *rows[1:]],
    "made to look like something else": lambda rows: [
        {**rows[0], "entry_type": LedgerEntryType.CREDENTIAL.value, "payload_json": "{}"}, *rows[1:]],
}


@pytest.mark.parametrize("change", CHANGES.values(), ids=list(CHANGES))
def test_redoing_the_hashes_does_not_hide_an_edit(world, change):
    with world.vault().session(world.agent) as session:
        for _ in range(4):
            session.tokenize("SSN 531-28-4417")
    path = world.dir / "ledger.db"
    assert verify_vault_audit(path, world.resolver, world.service.did).vault_entries == 4
    _rewrite(path, change)
    with pytest.raises(LedgerIntegrityError):
        verify_vault_audit(path, world.resolver, world.service.did)


def test_many_writers_leave_a_ledger_that_verifies(world):
    vaults = [world.vault() for _ in range(2)]

    def work(number):
        with vaults[number % 2].session(world.agent) as session:
            for _ in range(5):
                session.tokenize("SSN 531-28-4417")

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(work, range(8)))
    report = verify_vault_audit(world.dir / "ledger.db", world.resolver, world.service.did)
    assert report.vault_entries == 40


@pytest.mark.parametrize("record, hidden", [
    ({"first_name": "Bo", "note": "Bo paid"}, "Bo"),
    ({"pin": "731", "note": "he typed 731 twice"}, "731"),
    ({"password": "p$ss", "note": "login -pp$ss"}, "p$ss"),
    ({"full_name": "Rosa Lindqvist", "note": "see Rosa_Lindqvist.pdf"}, "Lindqvist"),
])
def test_a_replaced_value_is_replaced_again(world, record, hidden):
    with world.vault(resolvers=[PatternResolver(), FieldNameResolver()]).session(world.agent) as s:
        assert hidden not in json.dumps(s.tokenize(record))


def test_short_values_do_not_wreck_the_text(world):
    with world.vault(resolvers=[PatternResolver(), FieldNameResolver()]).session(world.agent) as s:
        record = {"first_name": "Bo", "pin": "12", "note": "bo went to 12 Boston shops"}
        assert s.tokenize(record)["note"] == record["note"]
