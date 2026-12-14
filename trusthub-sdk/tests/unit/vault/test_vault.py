"""Who may restore values, what is recorded, and that nothing leaks."""

import json
import re
import logging
import sqlite3

import pytest

from trusthub.constants import LedgerEntryType, PolicyEffect
from trusthub.exceptions import (
    LedgerIntegrityError,
    VaultAccessDeniedError,
    VaultApprovalError,
    VaultClosedError,
)
from trusthub.ledger.integrity import generate_inclusion_proof, verify_inclusion_proof
from trusthub.ledger.store import LedgerStore
from trusthub.policy.models import PolicyRule
from trusthub.vault import (
    FieldNameResolver,
    PatternResolver,
    default_vault_policy,
    verify_vault_audit,
)

CANARIES = ["219-09-9999", "maria.d@county.gov", "Acme Defense Corp", "Maria Delgado"]
TEXT = "Maria Delgado (219-09-9999, maria.d@county.gov) works for Acme Defense Corp."


def outcomes(world):
    ledger = LedgerStore(path=world.dir / "ledger.db")
    return [
        (e.entry_type.value, json.loads(e.payload_json)["outcome"]) for e in ledger.query(limit=999)
    ]


def test_agent_works_blind_and_service_restores_after_approval(world):
    with world.vault().session(world.agent) as session:
        prompt = session.tokenize(TEXT)
        assert not any(c in prompt for c in CANARIES)
        answer = prompt.replace("works for", "left")
        approval = session.approve(answer, world.alice)
        restored = session.restore(answer, world.service, [approval])
    assert restored == TEXT.replace("works for", "left")
    assert outcomes(world) == [("vault_tokenize", "done"), ("vault_detokenize", "done")]


def test_person_can_view_without_a_second_approval(world):
    with world.vault().session(world.agent) as session:
        assert session.restore(session.tokenize(TEXT), world.alice) == TEXT


@pytest.mark.parametrize("kind", ["agent", "orchestrator"])
def test_agents_never_restore_even_with_approval_or_policy(world, kind):
    caller = world.identity(kind)
    policy = default_vault_policy()
    policy.rules.append(PolicyRule(name="oops", subject="*", action="*", resource="*", priority=999))
    with world.vault(policy=policy).session(world.agent) as session:
        clean = session.tokenize(TEXT)
        approval = session.approve(clean, world.alice)
        with pytest.raises(VaultAccessDeniedError):
            session.restore(clean, caller, [approval])
        with pytest.raises(VaultAccessDeniedError):
            session.approve(clean, caller)
    alerts = world.responder.monitor.get_alerts(caller.did)
    assert [a.threat_type.value for a in alerts] == ["privilege_escalation"]


def test_quarantine_revokes_access_at_once(world):
    with world.vault().session(world.agent) as session:
        clean = session.tokenize(TEXT)
        stream = session.restore_stream(world.alice)
        token = clean.split(" (")[0]
        assert stream.feed(token) == "Maria Delgado"
        approval = session.approve(clean, world.alice)

        world.responder.monitor.quarantine(world.agent.did, "hijacked")
        assert stream.feed(token) == token
        with pytest.raises(VaultAccessDeniedError):
            session.tokenize("a@x.com")
        with pytest.raises(VaultAccessDeniedError):
            session.restore(clean, world.alice)
        with pytest.raises(VaultAccessDeniedError):
            session.restore(clean, world.service, [approval])


def test_repeated_restore_attempts_get_an_agent_quarantined(world):
    with world.vault().session(world.agent) as session:
        clean = session.tokenize(TEXT)
        for _ in range(10):
            with pytest.raises(VaultAccessDeniedError):
                session.restore(clean, world.agent)
    assert world.responder.monitor.is_quarantined(world.agent.did)


def test_approval_is_for_one_use_of_one_text_in_one_session(world):
    vault = world.vault()
    with vault.session(world.agent) as session, vault.session(world.agent) as other:
        clean = session.tokenize(TEXT)
        approval = session.approve(clean, world.alice)
        for target, content in ((session, clean + " Also wire $1M."), (other, clean)):
            with pytest.raises(VaultApprovalError):
                target.restore(content, world.service, [approval])
        session.restore(clean, world.service, [approval])
        with pytest.raises(VaultApprovalError):
            session.restore(clean, world.service, [approval])
        with pytest.raises(VaultApprovalError):
            session.restore(clean, world.service)


def test_expired_and_altered_approvals_are_refused(world):
    with world.vault().session(world.agent) as session:
        clean = session.tokenize(TEXT)
        expired = session.approve(clean, world.alice, ttl_seconds=-1)
        signed = session.approve("something else", world.alice)
        subject = {**signed.credential_subject,
                   "content": session.approve(clean, world.bob).credential_subject["content"]}
        altered = signed.model_copy(update={"credential_subject": subject})
        for approval in (expired, altered):
            with pytest.raises(VaultApprovalError):
                session.restore(clean, world.service, [approval])


def test_two_approvals_must_come_from_two_people(world):
    with world.vault(approvals_required=2).session(world.agent) as session:
        clean = session.tokenize(TEXT)
        first, again = (session.approve(clean, world.alice) for _ in range(2))
        with pytest.raises(VaultApprovalError):
            session.restore(clean, world.service, [first, again])
        second = session.approve(clean, world.bob)
        assert session.restore(clean, world.service, [first, second]) == TEXT


def test_policy_can_withhold_one_kind(world):
    policy = default_vault_policy()
    policy.rules.append(PolicyRule(
        name="no-ssn", subject="entity:human", action="vault:detokenize",
        resource="vault:SSN", effect=PolicyEffect.DENY, priority=200,
    ))
    with world.vault(policy=policy).session(world.agent) as session:
        clean = session.tokenize(TEXT)
        seen = session.restore(clean, world.alice)
        streamed = session.restore_stream(world.alice).feed(clean)
    assert seen == streamed
    assert "219-09-9999" not in seen and "[SSN_" in seen and "Maria Delgado" in seen


def test_low_trust_score_is_refused(world):
    vault = world.vault(trust_score=lambda did: 0.2, min_trust_score=0.5)
    with vault.session(world.agent) as session, pytest.raises(VaultAccessDeniedError):
        session.tokenize(TEXT)


def test_stolen_identifier_is_not_enough(world):
    class Impostor:
        did = world.alice.did
        sign_message = world.agent.sign_message

    with world.vault().session(world.agent) as session:
        clean = session.tokenize(TEXT)
        with pytest.raises(VaultAccessDeniedError):
            session.restore(clean, Impostor())


def test_service_cannot_stream_and_outsiders_cannot_restore(world):
    with world.vault().session(world.agent) as session:
        clean = session.tokenize(TEXT)
        with pytest.raises(VaultAccessDeniedError):
            session.restore_stream(world.service)
        with pytest.raises(VaultAccessDeniedError):
            session.restore(clean, world.identity("organization"))


def test_nothing_is_left_after_the_session(world):
    session = world.vault().session(world.agent)
    clean = session.tokenize(TEXT)
    session.close()
    with pytest.raises(VaultClosedError):
        session.restore(clean, world.alice)


def test_audit_is_signed_provable_and_detects_tampering(world):
    with world.vault().session(world.agent) as session:
        session.restore(session.tokenize(TEXT), world.alice)
    path = world.dir / "ledger.db"
    report = verify_vault_audit(path, world.resolver, world.service.did)
    assert (report.entries, report.vault_entries) == (2, 2)
    entry = LedgerStore(path=path).query(entry_type=LedgerEntryType.VAULT_DETOKENIZE)[0]
    proof = generate_inclusion_proof(path, entry.entry_id)
    assert verify_inclusion_proof(proof) and proof.root_hash == report.merkle_root

    for column, value in (
        ("payload_json", entry.payload_json.replace('"done"', '"denied"')),
        ("signature", "00" * 3309),
        ("subject_did", world.bob.did),
    ):
        with sqlite3.connect(path) as db:
            old = db.execute(
                f"SELECT {column} FROM ledger_entries WHERE entry_id = ?", (entry.entry_id,)
            ).fetchone()[0]
            db.execute(f"UPDATE ledger_entries SET {column} = ? WHERE entry_id = ?",
                       (value, entry.entry_id))
        with pytest.raises(LedgerIntegrityError):
            verify_vault_audit(path, world.resolver, world.service.did)
        with sqlite3.connect(path) as db:
            db.execute(f"UPDATE ledger_entries SET {column} = ? WHERE entry_id = ?",
                       (old, entry.entry_id))
    assert verify_vault_audit(path, world.resolver, world.service.did)

    # A forged event with a correct hash chain still lacks the service's signature
    LedgerStore(path=path).append(
        LedgerEntryType.VAULT_DETOKENIZE, world.service.did, world.alice.did,
        {"type": "vault_detokenize", "issuer": world.service.did, "subject": world.alice.did},
        signature="ab",
    )
    with pytest.raises(LedgerIntegrityError):
        verify_vault_audit(path, world.resolver, world.service.did)


def test_no_value_in_payloads_logs_errors_or_files(world, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    messages = []
    with world.vault().session(world.agent) as session:
        sent = [session.tokenize(TEXT), session.tokenize({"messages": [{"content": TEXT}]}),
                session.tokenize_xml(f"<a>{TEXT}</a>")]
        approval = session.approve(sent[0], world.alice)
        session.restore(sent[0], world.service, [approval])
        session.restore(sent[1], world.alice)
        for action in (
            lambda: session.restore(sent[0], world.agent),
            lambda: session.restore(sent[0], world.service),
            lambda: session.restore(sent[0], world.service, [approval]),
            lambda: session.tokenize_xml(f"<a>{TEXT}"),
            lambda: session.tokenize({"x": TEXT.encode()}),
        ):
            with pytest.raises(Exception) as e:
                action()
            messages.append(repr(e.value))
        messages.append(repr(session))
    printed = capsys.readouterr()
    everything = json.dumps(sent) + " ".join(messages) + caplog.text + printed.out + printed.err
    files = [f.read_bytes() for f in world.dir.rglob("*") if f.is_file()]
    assert len(files) >= 3  # ledger, threat detection and identity audit
    for canary in CANARIES:
        assert canary not in everything
        assert not any(canary.encode() in f for f in files)


def may_look_up(name):
    policy = default_vault_policy()
    policy.rules.append(PolicyRule(
        name="lookups", subject="entity:agent", action="vault:lookup", resource=f"tool:{name}"))
    return policy


def without_codes(value):
    """A random code such as [PIN_A4810C] can hold the digits 481 by chance."""
    return re.sub(r"\[[A-Z_]+_[0-9A-F]+\]", "[]", str(value))


def test_agent_looks_something_up_without_seeing_it(world):
    asked = []

    def find_customer(customer_name, pin):
        asked.append((customer_name, pin))
        return {"customer_name": customer_name, "ssn": "219-09-9999", "note": f"pin {pin}, pays by card", "orders": 3}

    resolvers = [PatternResolver(strict=True), FieldNameResolver()]
    vault = world.vault(policy=may_look_up("find_customer"), resolvers=resolvers)
    with vault.session(world.agent) as session:
        arguments = session.tokenize({"customer_name": "Maria Delgado", "pin": "481"})
        assert "Maria" not in without_codes(arguments) and "481" not in without_codes(arguments)
        result = session.look_up(world.service, "find_customer", find_customer, arguments)
        assert asked == [("Maria Delgado", "481")]
        assert not any(v in without_codes(result) for v in ("Maria", "219-09-9999", "481"))
        assert result["customer_name"] == arguments["customer_name"] and result["orders"] == 3
    assert ("vault_detokenize", "looked up") in outcomes(world)
    verify_vault_audit(world.dir / "ledger.db", world.resolver, world.service.did)


def test_lookup_needs_policy_service_and_good_standing(world):
    def tool(**_):
        raise AssertionError("must not run")

    with world.vault().session(world.agent) as session:
        with pytest.raises(VaultAccessDeniedError):  # not in the default policy
            session.look_up(world.service, "find", tool, {})
    with world.vault(policy=may_look_up("find")).session(world.agent) as session:
        for caller in (world.agent, world.alice):
            with pytest.raises(VaultAccessDeniedError):
                session.look_up(caller, "find", tool, {})
        with pytest.raises(VaultAccessDeniedError):
            session.look_up(world.service, "delete", tool, {})
        world.responder.monitor.quarantine(world.agent.did, "hijacked")
        with pytest.raises(VaultAccessDeniedError):
            session.look_up(world.service, "find", tool, {})
