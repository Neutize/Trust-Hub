"""One organization must not be able to slow, fill or lock out the service for others."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from trusthub.gateway.hosted import MAX_BODY, create_hosted_gateway

SERVICE = {"Authorization": "Bearer svc"}
DID = "did:trusthub:acme:agent1"


def _client(folder, **options) -> AsyncClient:
    app = create_hosted_gateway(service_token="svc", data_dir=folder, **options)
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture
async def client(tmp_path):
    async with _client(tmp_path / "data") as c:
        yield c


async def _key(client, org, trial=True):
    r = await client.post("/console/billing/signup", headers=SERVICE, json={
        "org_id": org, "start_trial": trial, "client_id": org})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['api_key']}"}


async def _new_key(client, key, **extra):
    r = await client.post("/console/billing/keys", headers=key, json={"name": "k", **extra})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['api_key']}"}


async def _check(client, key, resource="/crm", did=DID, entity_type="agent"):
    r = await client.post("/console/aarts/check", headers=key, json={
        "identity_did": did, "entity_type": entity_type, "resource": resource, "action": "read"})
    return r.json()["decision"] if r.status_code == 200 else r.status_code


async def test_large_requests_are_refused(client):
    key = await _key(client, "acme")
    for path in ("/console/policy/rules", "/sessions/handshake/init", "/console/billing/keys"):
        r = await client.post(path, headers=key, content=b"x" * (MAX_BODY + 1))
        assert r.status_code == 413, path

    async def in_pieces():
        for _ in range(40):
            yield b"x" * 1024

    r = await client.post("/console/policy/rules", headers=key, content=in_pieces())
    assert r.status_code == 413


async def test_unfinished_handshakes_are_limited(client, monkeypatch):
    from trusthub.gateway import session_manager
    from trusthub.transport.handshake import PQuAKEInitiator

    monkeypatch.setattr(session_manager, "MAX_PENDING", 3)
    key = await _key(client, "acme")

    async def start(session_id):
        message = PQuAKEInitiator(DID).create_init()
        message["ephemeral_kem_public_key"] = message["ephemeral_kem_public_key"].hex()
        r = await client.post("/sessions/handshake/init", headers=key,
                              json={**message, "session_id": session_id})
        return r.status_code

    assert [await start(f"s{i}") for i in range(4)] == [200, 200, 200, 400]
    monkeypatch.setattr(session_manager, "HANDSHAKE_SECONDS", -1)
    assert await start("later") == 200
    assert await start("x" * 200) == 400


async def test_more_keys_do_not_mean_more_requests(client):
    key = await _key(client, "acme", trial=False)
    answers = []
    for _ in range(3):
        key = await _new_key(client, key)
        answers += [(await client.get("/console/policy/rules", headers=key)).status_code
                    for _ in range(15)]
    assert answers.count(200) == 30 and answers[-1] == 429


async def test_active_keys_are_limited(client):
    key = await _key(client, "acme")
    for _ in range(19):
        await _new_key(client, key)
    r = await client.post("/console/billing/keys", headers=key, json={"name": "one more"})
    assert r.status_code == 409


async def test_idle_organizations_make_room_for_others(tmp_path):
    async with _client(tmp_path / "data", max_loaded_orgs=2) as client:
        paying = await _key(client, "paying")
        await client.post("/console/billing/subscription", headers=SERVICE, json={
            "org_id": "paying", "tier": "pro", "stripe_subscription_id": "sub_test"})
        r = await client.post("/console/aarts/policies", headers=paying,
                              json={"name": "p", "blocked_resources": ["/payroll*"]})
        assert r.status_code == 200
        for i in range(4):  # none of these may lock anyone out, and a trial is not a customer
            free = await _key(client, f"free-{i}", trial=i % 2 == 0)
            r = await client.get("/console/policy/rules", headers=free)
            assert r.status_code == 200
        loaded = client._transport.app._organizations._apps
        assert list(loaded) == ["paying", "free-3"]  # free ones are unloaded first

        for path, body in (
            ("/console/rwa/jurisdictions", {
                "jurisdiction_code": "KE", "name": "Kenya", "regulatory_body": "CMA",
                "regulatory_body_did": "did:trusthub:ke:cma"}),
            ("/console/rwa/compliance/rules", {
                "jurisdiction": "KE", "rule_type": "valuation_cap",
                "parameters": {"max_value": 1e6}}),
            ("/console/rwa/credentials", {
                "issuer_did": "did:trusthub:ke:cma", "subject_did": DID, "jurisdiction": "KE",
                "asset_type": "real_estate", "asset_identifier": "LR-1", "valuation": 5.5}),
        ):
            r = await client.post(path, headers=paying, json=body)
            assert r.status_code == 200, r.text
        await client.put("/console/org/paying/federation", headers=paying,
                         json={"trusted_orgs": ["city"]})

        assert client._transport.app._organizations._unload_one()
        assert client._transport.app._organizations._unload_one()
        assert "paying" not in loaded
        r = await client.get("/console/rwa/credentials", headers=paying)
        assert r.json()["credentials"][0]["asset_identifier"] == "LR-1"
        r = await client.get("/console/rwa/compliance/rules", headers=paying)
        assert r.json()["rules"][0]["parameters"] == {"max_value": 1e6}
        r = await client.get("/console/rwa/governance/verify", headers=paying)
        assert r.json() == {"valid": True, "total_records": 3, "errors": []}
        r = await client.get("/console/org/paying/federation", headers=paying)
        assert r.json()["status"] == "active"
        assert await _check(client, paying, resource="/payroll/1") == "deny"  # nothing was lost


async def test_a_newline_does_not_skip_plan_limits(client):
    key = await _key(client, "acme", trial=False)
    for path in ("/console/identity/dids%0A", "/console/skillid/skills%0A"):
        assert (await client.post(path, headers=key, json={"org": "acme"})).status_code == 400


async def test_an_agent_key_can_only_check_and_report(client):
    owner = await _key(client, "acme")
    agent = await _new_key(client, owner, scope="check", identity_did=DID)
    assert await _check(client, agent) == "allow"
    event = {"identity_did": DID, "event_type": "api_call"}
    assert (await client.post("/console/adr/events", headers=agent, json=event)).status_code == 200

    body = {"identity_did": DID, "reason": "test"}
    assert (await client.post("/console/adr/quarantine", headers=owner, json=body)).status_code == 200
    assert await _check(client, agent) == "quarantine"
    for method, path in (
        ("DELETE", f"/console/adr/quarantine/{DID}"), ("GET", "/console/aarts/policies"),
        ("POST", "/console/aarts/policies"), ("POST", "/console/billing/keys"),
        ("GET", "/console/billing/keys"), ("POST", "/console/aarts/check/"),
    ):
        r = await client.request(method, path, headers=agent, json={})
        assert r.status_code == 403, path
    assert await _check(client, agent) == "quarantine"


@pytest.mark.parametrize("other", [
    DID + " ", DID + "\n", " " + DID, DID.upper(), DID + "#key-pqc-1", DID + "\u200b",
])
async def test_quarantine_covers_other_spellings(client, other):
    key = await _key(client, "acme")
    await client.post("/console/adr/quarantine", headers=key,
                      json={"identity_did": DID, "reason": "test"})
    assert await _check(client, key, did=other) in ("quarantine", "deny")


async def test_the_caller_does_not_choose_the_entity_type(client):
    key = await _key(client, "acme")
    await client.post("/console/aarts/policies", headers=key, json={
        "name": "agents", "entity_types": ["agent"], "blocked_resources": ["/payroll*"]})
    made = {
        kind: (await client.post("/console/identity/dids", headers=key,
                                 json={"org": "acme", "entity_type": kind})).json()["did"]
        for kind in ("agent", "human")
    }
    for did, expected in ((made["agent"], "deny"), (made["human"], "allow"), (DID, "deny")):
        assert await _check(client, key, "/payroll/1", did, entity_type="human") == expected

    await client.put(f"/console/identity/dids/{made['human']}/deactivate", headers=key)
    assert await _check(client, key, "/crm", made["human"], entity_type="human") == "deny"


async def test_policy_rules_and_deactivation_survive_a_restart(tmp_path):
    test = {"agent_did": DID, "action": "read", "resource": "/payroll"}
    async with _client(tmp_path / "data") as client:
        key = await _key(client, "acme")
        await client.post("/console/policy/rules", headers=key, json={
            "name": "no", "subject": "*", "resource": "/payroll*", "effect": "deny"})
        did = (await client.post("/console/identity/dids", headers=key,
                                 json={"org": "acme"})).json()["did"]
        await client.put(f"/console/identity/dids/{did}/deactivate", headers=key)
    async with _client(tmp_path / "data") as client:
        r = await client.post("/console/policy/test", headers=key, json=test)
        assert r.json()["reason"] == "Matched rule 'no'"
        assert await _check(client, key, did=did) == "deny"
        await client.delete("/console/policy/rules/no", headers=key)
    async with _client(tmp_path / "data") as client:
        r = await client.post("/console/policy/test", headers=key, json=test)
        assert r.json()["effect"] == "deny"  # refuse by default, as before the restart


async def test_long_policy_text_is_refused(client):
    key = await _key(client, "acme")
    rule = {"name": "slow", "subject": "*", "resource": "*" + "a" * 300, "effect": "allow"}
    assert (await client.post("/console/policy/rules", headers=key, json=rule)).status_code == 422
    test = {"agent_did": DID, "resource": "a" * 2000}
    assert (await client.post("/console/policy/test", headers=key, json=test)).status_code == 422


async def test_a_key_file_from_before_scopes_still_works(tmp_path):
    import sqlite3

    async with _client(tmp_path / "data") as client:
        key = await _key(client, "acme")
    with sqlite3.connect(tmp_path / "data" / "billing.db") as db:
        db.execute("ALTER TABLE api_keys DROP COLUMN scope")
        db.execute("ALTER TABLE api_keys DROP COLUMN identity_did")
    async with _client(tmp_path / "data") as client:
        r = await client.get("/console/billing/keys", headers=key)
        assert r.json()["keys"][0]["scope"] == "full"


async def test_an_agent_key_speaks_only_for_its_own_identity(client):
    owner = await _key(client, "acme")
    r = await client.post("/console/billing/keys", headers=owner, json={"scope": "check"})
    assert r.status_code == 422
    agent = await _new_key(client, owner, scope="check", identity_did=DID)
    for other in (DID + "2", DID + "/", DID + "?v=1", DID.replace("agent", "%61gent"), DID.upper()):
        assert await _check(client, agent, did=other) == 403
        event = {"identity_did": other, "event_type": "data_exfiltration_attempt"}
        mixed = {"events": [{"identity_did": DID, "event_type": "api_call"}, event]}
        for body in (event, mixed):
            r = await client.post("/console/adr/events", headers=agent, json=body)
            assert r.status_code == 403
    assert (await client.get("/console/adr/quarantine", headers=owner)).json()["total"] == 0


async def test_one_check_is_quick_with_the_largest_policies(client):
    import time

    key = await _key(client, "acme")
    sent = []
    for i in range(12):
        sent.append((await client.post("/console/aarts/policies", headers=key, json={
            "name": f"p{i}", "blocked_resources": ["*" + "a?" * 100 + f"{n}" for n in range(50)],
        })).status_code)
    assert set(sent) == {409}  # only 25 of these in total
    for i in range(12):
        await client.post("/console/aarts/policies", headers=key, json={
            "name": f"p{i}", "blocked_resources": ["*" + "a*" * 120 + f"z{n}" for n in range(50)]})
    await client.post("/console/aarts/policies", headers=key, json={
        "name": "bracket", "blocked_resources": ["[a]"]})
    assert (await client.get("/console/aarts/policies", headers=key)).json()["total"] == 10
    start = time.perf_counter()
    assert await _check(client, key, "/" + "a%41/" * 200) == "allow"
    assert time.perf_counter() - start < 0.5


async def test_rwa_records_are_limited(client, monkeypatch):
    from trusthub.billing.models import BillingTier
    from trusthub.gateway.routes.console import rwa

    monkeypatch.setitem(rwa.MAX_RECORDS, BillingTier.FREE, 2)
    key = await _key(client, "acme", trial=False)
    place = {"jurisdiction_code": "KE", "name": "Kenya", "regulatory_body": "CMA",
             "regulatory_body_did": "did:trusthub:ke:cma"}
    rule = {"jurisdiction": "KE", "rule_type": "kyc", "parameters": {"x": "y" * 4000}}
    assert (await client.post("/console/rwa/jurisdictions", headers=key, json=place)).status_code == 200
    r = await client.post("/console/rwa/compliance/rules", headers=key, json=rule)
    assert r.status_code == 422
    answers = [(await client.post("/console/rwa/jurisdictions", headers=key, json=place)).status_code
               for _ in range(2)]
    assert answers == [200, 402]


async def test_full_storage_does_not_stop_safety_actions(client, monkeypatch):
    from trusthub.billing.models import BillingTier
    from trusthub.gateway import hosted

    key = await _key(client, "acme")
    monkeypatch.setitem(hosted.MAX_STORED, BillingTier.PRO, 1)
    for path, body, expected in (
        ("/console/identity/dids", {"org": "acme"}, 402),
        ("/console/adr/quarantine", {"identity_did": DID, "reason": "test"}, 200),
        ("/console/policy/rules", {"name": "no", "subject": "*", "effect": "deny"}, 200),
        ("/console/aarts/policies", {"name": "no", "blocked_resources": ["*"]}, 200),
    ):
        assert (await client.post(path, headers=key, json=body)).status_code == expected, path


async def test_a_command_as_a_resource_gets_a_clear_answer(client):
    key = await _key(client, "acme")
    r = await client.post("/console/aarts/check", headers=key, json={
        "identity_did": DID, "entity_type": "agent", "action": "run", "resource": "SELECT 1;\n--"})
    assert r.json()["decision"] == "deny"
    assert "line break" in r.json()["reason"] and "failure" not in r.json()["reason"]


async def test_json_that_cannot_be_saved_is_refused(client):
    key = {**await _key(client, "acme"), "content-type": "application/json"}
    deep = '{"a":' + "[" * 40 + "]" * 40 + "}"
    for body in ('{"name":"\\ud800"}', deep, "[" * 20_000):
        r = await client.post("/console/policy/roles", headers=key, content=body)
        assert r.status_code == 400, body[:20]
    assert (await client.get("/console/policy/roles", headers=key)).status_code == 200
