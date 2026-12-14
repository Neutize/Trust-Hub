"""A person has to say yes first: what an agent, or a hurried person, could try against that."""

from __future__ import annotations

import asyncio
import time

import pytest
from httpx import ASGITransport, AsyncClient

from trusthub.aarts import approvals
from trusthub.audit.decisions import verify_lines
from trusthub.gateway.hosted import create_hosted_gateway
from trusthub.gateway.server import create_gateway

SERVICE = {"Authorization": "Bearer test-service-token"}
AGENT = "did:trusthub:acme:billing-bot"
WIRE = {"identity_did": AGENT, "entity_type": "agent", "action": "send",
        "resource": "payment:wire", "details": "$12,000 to vendor V-88"}
CHECK, RULES, LIST = "/console/aarts/check", "/console/policy/rules", "/console/aarts/approvals"


class Company:
    """One customer with two people and an agent, each with a key of their own."""

    def __init__(self, client):
        self.client = client

    async def start(self, org="acme"):
        r = await self.client.post("/console/billing/signup", headers=SERVICE, json={
            "org_id": org, "start_trial": True, "client_id": org})
        self.org, self.ana = org, {"Authorization": f"Bearer {r.json()['api_key']}"}
        self.ben = await self.new_key(name="Ben")
        self.agent = await self.new_key(name="bot", scope="check", identity_did=AGENT)
        return self

    async def new_key(self, **body):
        r = await self.client.post("/console/billing/keys", headers=self.ana, json=body)
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['api_key']}"}

    async def rule(self, **changes):
        r = await self.client.post(RULES, headers=self.ana, json={
            "name": "wires", "subject": "*", "action": "send", "resource": "payment:*",
            "effect": "ask", **changes})
        assert r.status_code == 200, r.text

    async def check(self, key=None, **changes):
        r = await self.client.post(CHECK, headers=key or self.agent, json={**WIRE, **changes})
        assert r.status_code == 200, r.text
        return r.json()

    async def vote(self, approval_id, key, person="Ana", approve=True):
        return await self.client.post(f"{LIST}/{approval_id}", headers=key,
                                      json={"person": person, "approve": approve})


@pytest.fixture
def make_gateway(tmp_path):
    return lambda **more: create_hosted_gateway("test-service-token", tmp_path / "data", **more)


@pytest.fixture
async def company(make_gateway):
    async with AsyncClient(
        transport=ASGITransport(app=make_gateway()), base_url="http://test"
    ) as client:
        yield await Company(client).start()


async def test_ask_approve_use(company):
    await company.rule()
    asked = await company.check()
    assert asked["decision"] == "needs_approval" and "wires" in asked["reason"]
    approval = asked["approval_id"]
    assert (await company.check())["approval_id"] == approval  # asking again is the same request
    assert (await company.check(approval_id=approval))["decision"] == "needs_approval"
    waiting = (await company.client.get(LIST, headers=company.ana)).json()["waiting"]
    assert [w["details"] for w in waiting] == [WIRE["details"]]
    assert (await company.vote(approval, company.ana)).json()["state"] == "approved"
    used = await company.check(approval_id=approval)
    assert used["decision"] == "allow" and used["reason"] == "Approved by Ana"


async def test_a_yes_works_once(company):
    await company.rule()
    approval = (await company.check())["approval_id"]
    await company.vote(approval, company.ana)
    answers = await asyncio.gather(*(company.check(approval_id=approval) for _ in range(8)))
    assert sorted(a["decision"] for a in answers) == ["allow"] + ["deny"] * 7


@pytest.mark.parametrize("change", [
    {"details": "$12,000 to vendor V-89"}, {"resource": "payment:wire2"}, {"details": ""},
    {"skill_ids": ["x"]},
])
async def test_a_yes_is_only_for_exactly_what_was_shown(company, change):
    await company.rule()
    approval = (await company.check())["approval_id"]
    await company.vote(approval, company.ana)
    assert (await company.check(approval_id=approval, **change))["decision"] == "deny"
    assert (await company.check(approval_id=approval))["decision"] == "allow"


async def test_another_agent_cannot_use_it(company):
    await company.rule()
    approval = (await company.check())["approval_id"]
    await company.vote(approval, company.ana)
    other = {"identity_did": "did:trusthub:acme:other", "approval_id": approval}
    assert (await company.check(company.ana, **other))["decision"] == "deny"


async def test_an_agent_cannot_answer_itself(company):
    await company.rule()
    approval = (await company.check())["approval_id"]
    for method, path in (("POST", f"{LIST}/{approval}"), ("GET", LIST),
                         ("GET", "/console/aarts/decisions"), ("PUT", "/console/adr/slow-misuse")):
        r = await company.client.request(method, path, headers=company.agent,
                                         json={"person": "Ana", "approve": True})
        assert r.status_code == 403, path


async def test_the_key_that_asked_cannot_approve_even_if_it_may_do_everything(company):
    await company.rule()
    approval = (await company.check(company.ana))["approval_id"]
    r = await company.vote(approval, company.ana)
    assert r.status_code == 409 and "key of its own" in r.json()["detail"]
    assert (await company.vote(approval, company.ana, approve=False)).json()["state"] == "refused"


async def test_a_no_is_final(company):
    await company.rule()
    approval = (await company.check())["approval_id"]
    assert (await company.vote(approval, company.ana, approve=False)).json()["state"] == "refused"
    assert (await company.vote(approval, company.ben, "Ben")).status_code == 409
    assert (await company.check(approval_id=approval))["decision"] == "deny"
    assert (await company.check())["approval_id"] != approval


async def test_two_people(company):
    await company.rule(approvals=2)
    approval = (await company.check())["approval_id"]
    assert (await company.vote(approval, company.ana)).json()["state"] == "waiting"
    assert (await company.check(approval_id=approval))["decision"] == "needs_approval"
    for key, person in ((company.ana, "Ana"), (company.ana, "Ben"), (company.ben, " ana ")):
        assert (await company.vote(approval, key, person)).status_code == 409
    assert (await company.vote(approval, company.ben, "Ben")).json()["state"] == "approved"
    assert (await company.check(approval_id=approval))["reason"] == "Approved by Ana and Ben"


async def test_one_yes_is_not_enough_after_the_rule_got_stricter(company):
    await company.rule()
    approval = (await company.check())["approval_id"]
    await company.vote(approval, company.ana)
    await company.rule(approvals=2)
    assert (await company.check(approval_id=approval))["decision"] == "deny"


async def test_a_yes_does_not_beat_a_rule_that_refuses_or_a_quarantine(company):
    await company.rule()
    approval = (await company.check())["approval_id"]
    await company.vote(approval, company.ana)
    await company.rule(name="stop", effect="deny", priority=500)
    assert (await company.check(approval_id=approval))["decision"] == "deny"
    await company.client.delete(f"{RULES}/stop", headers=company.ana)
    await company.client.post("/console/adr/quarantine", headers=company.ana,
                              json={"identity_did": AGENT, "reason": "test"})
    assert (await company.check(approval_id=approval))["decision"] == "quarantine"


async def test_both_sides_can_be_too_late(company, monkeypatch):
    await company.rule()
    first = (await company.check())["approval_id"]
    second = (await company.check(details="another"))["approval_id"]
    await company.vote(second, company.ana)
    now = time.time()
    monkeypatch.setattr(approvals.time, "time", lambda: now + 3700)
    r = await company.vote(first, company.ana)
    assert r.status_code == 409 and "expired" in r.json()["detail"]
    late = await company.check(details="another", approval_id=second)
    assert late["decision"] == "deny"


@pytest.mark.parametrize("spelling", ["PAYMENT:wire", "payment:wire ", "payment:x/../wire"])
async def test_other_spellings_do_not_avoid_the_question(company, spelling):
    await company.rule()
    assert (await company.check(resource=spelling))["decision"] != "allow"


async def test_an_agent_cannot_bury_people_in_requests(company, monkeypatch):
    monkeypatch.setattr(approvals, "MAX_WAITING_PER_AGENT", 5)
    await company.rule()
    answers = [await company.check(details=str(i)) for i in range(7)]
    assert [a["decision"] for a in answers] == ["needs_approval"] * 5 + ["deny"] * 2


async def test_another_customer_sees_and_changes_nothing(company):
    await company.rule()
    approval = (await company.check())["approval_id"]
    other = await Company(company.client).start("other")
    r = await company.client.get(LIST, headers=other.ana)
    assert r.json() == {"waiting": [], "answered": []}
    assert (await company.vote(approval, other.ana)).status_code == 409
    mine = (await company.client.get("/console/aarts/decisions", headers=other.ana)).json()
    assert mine["entries"] == []


async def test_everything_survives_a_restart_and_the_record_shows_who_decided(
    company, make_gateway
):
    await company.rule()
    approval = (await company.check())["approval_id"]
    await company.vote(approval, company.ana)
    receipt = (await company.client.get(
        "/console/aarts/decisions/receipt", headers=company.ana)).json()
    key = (await company.client.get("/signing-key")).json()["public_key"]
    async with AsyncClient(
        transport=ASGITransport(app=make_gateway()), base_url="http://test"
    ) as client:
        company.client = client
        assert (await client.get("/signing-key")).json()["public_key"] == key
        assert (await company.check(approval_id=approval))["decision"] == "allow"
        export = await client.get("/console/aarts/decisions/export", headers=company.ana)
        from trusthub.audit.decisions import Seal
        assert verify_lines(export.text.splitlines(), key, [Seal(**receipt)]).last == 4
        entries = (await client.get(
            "/console/aarts/decisions", headers=company.ana)).json()["entries"]
    kinds = [(e["kind"], e["facts"].get("decision")) for e in reversed(entries)]
    assert kinds == [("rule saved", None), ("check", "needs_approval"), ("approved", None),
                     ("check", "allow")]
    assert entries[1]["facts"]["person"] == "Ana" and entries[1]["facts"]["key"]
    assert entries[0]["facts"]["approval"] == approval
    assert WIRE["details"] not in export.text  # shown to the person, not kept in the record


async def test_nothing_is_allowed_without_a_trace(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    app = create_gateway()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.post(CHECK, json=WIRE)).json()["decision"] == "allow"
        app.state.decisions.close()
        answer = (await client.post(CHECK, json=WIRE)).json()
    assert answer["decision"] == "deny" and "recorded" in answer["reason"]


async def test_a_passphrase_protects_the_signing_key(tmp_path):
    from trusthub.exceptions import InvalidPassphraseError

    create_hosted_gateway("t", tmp_path, key_passphrase="one")
    assert not (tmp_path / "service-identity.key").exists()
    with pytest.raises(InvalidPassphraseError):
        create_hosted_gateway("t", tmp_path, key_passphrase="two")


def test_an_older_version_refuses_what_a_person_should_approve(tmp_path):
    """After going back to the version before, such a rule must not let anything through."""
    import sqlite3

    from trusthub.constants import PolicyEffect
    from trusthub.policy.models import PolicyRule
    from trusthub.policy.store import PolicyStore

    store = PolicyStore(tmp_path / "policy.db")
    store.add_rule(PolicyRule(name="wires", subject="*", effect=PolicyEffect.ASK, approvals=2))
    store.add_rule(PolicyRule(name="no", subject="*", effect=PolicyEffect.DENY))
    with sqlite3.connect(tmp_path / "policy.db") as db:
        assert {e for (e,) in db.execute("SELECT effect FROM policy_rules")} == {"deny"}
        db.execute("INSERT OR REPLACE INTO policy_rules (name, subject, action, resource, effect,"
                   " priority) VALUES ('old', '*', '*', '*', 'deny', 1)")
    rules = {r.name: (r.effect, r.approvals) for r in store.list_rules()}
    assert rules == {"wires": (PolicyEffect.ASK, 2), "no": (PolicyEffect.DENY, 1),
                     "old": (PolicyEffect.DENY, 1)}
