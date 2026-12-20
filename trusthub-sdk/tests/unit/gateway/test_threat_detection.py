"""Threat detection on the hosted gateway, through its real HTTP routes."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from trusthub.gateway.hosted import create_hosted_gateway

DID = "did:trusthub:acme:agent1"


@pytest.fixture
def data_dir(tmp_path):
    return tmp_path / "data"


def _client(data_dir) -> AsyncClient:
    app = create_hosted_gateway(service_token="svc", data_dir=data_dir)
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture
async def client(data_dir):
    async with _client(data_dir) as c:
        yield c


async def _key(client, org, trial=True):
    r = await client.post(
        "/console/billing/signup",
        json={"org_id": org, "start_trial": trial, "client_id": org},
        headers={"Authorization": "Bearer svc"},
    )
    return {"Authorization": f"Bearer {r.json()['api_key']}"}


async def _check(client, key, resource="/crm", action="read", did=DID, **extra):
    r = await client.post("/console/aarts/check", headers=key, json={
        "identity_did": did, "entity_type": "agent", "resource": resource,
        "action": action, **extra,
    })
    assert r.status_code == 200, r.text
    return r.json()


async def _report(client, key, event_type, did=DID, **extra):
    return await client.post("/console/adr/events", headers=key, json={
        "identity_did": did, "event_type": event_type, **extra,
    })


async def test_runtime_checks_are_recorded_as_activity(client):
    key = await _key(client, "acme")
    await _check(client, key)
    stats = (await client.get("/console/adr/stats", headers=key)).json()
    assert (stats["total_events"], stats["monitored_identities"]) == (1, 1)
    profiles = (await client.get("/console/adr/profiles", headers=key)).json()["profiles"]
    assert profiles[0]["identity_did"] == DID


async def test_reported_exfiltration_quarantines_and_stops_the_agent(client):
    key = await _key(client, "acme")
    assert (await _check(client, key))["decision"] == "allow"

    r = (await _report(client, key, "data_exfiltration_attempt", resource="/payroll")).json()
    assert r["results"][0]["quarantined"] is True
    assert r["results"][0]["incident"]["action_taken"] == "quarantine"

    assert (await _check(client, key))["decision"] == "quarantine"
    assert (await _check(client, key, did="did:trusthub:acme:other"))["decision"] == "allow"
    again = (await _report(client, key, "api_call")).json()
    assert again["results"][0] == {
        "identity_did": DID, "recorded": False, "quarantined": True,
    }

    incidents = (await client.get("/console/adr/incidents", headers=key)).json()["incidents"]
    r = await client.post(
        f"/console/adr/incidents/{incidents[0]['incident_id']}/resolve",
        headers=key, json={"notes": "reviewed", "unquarantine": True},
    )
    assert r.json()["resolved"] is True
    assert (await _check(client, key))["decision"] == "allow"


async def test_agent_probing_blocked_resources_is_flagged_not_quarantined(client):
    key = await _key(client, "acme")
    await client.post("/console/aarts/policies", headers=key, json={
        "name": "no-payroll", "blocked_resources": ["/payroll*"],
    })
    answers = [await _check(client, key, resource=f"/payroll/{i}") for i in range(7)]
    assert {a["decision"] for a in answers} == {"deny"}
    alerts = (await client.get("/console/adr/alerts", headers=key)).json()["alerts"]
    assert [a["threat_type"] for a in alerts] == ["privilege_escalation"]
    assert (await _check(client, key))["decision"] == "allow"


async def test_another_organization_sees_and_affects_nothing(client):
    acme, rival = await _key(client, "acme"), await _key(client, "rival")
    await _report(client, acme, "shadow_escape_attempt")
    for path in ("alerts", "incidents", "quarantine", "profiles"):
        body = (await client.get(f"/console/adr/{path}", headers=rival)).json()
        assert body["total"] == 0, path
    # The same DID string in another organization is a different identity
    assert (await _check(client, rival))["decision"] == "allow"
    await client.delete(f"/console/adr/quarantine/{DID}", headers=rival)
    assert (await _check(client, acme))["decision"] == "quarantine"


async def test_quarantine_and_incidents_survive_a_restart(client, data_dir):
    key = await _key(client, "acme")
    await _report(client, key, "data_exfiltration_attempt")
    async with _client(data_dir) as restarted:
        assert (await _check(restarted, key))["decision"] == "quarantine"
        incidents = (await restarted.get("/console/adr/incidents", headers=key)).json()
        assert incidents["total"] == 1


async def test_batch_is_checked_per_event_and_counted_in_the_plan(client):
    key = await _key(client, "acme")

    async def requests_so_far() -> int:
        usage = (await client.get("/console/billing/usage/acme", headers=key)).json()
        return usage["totals"]["total_requests"]

    before = await requests_so_far()
    r = await client.post("/console/adr/events", headers=key, json={"events": [
        {"identity_did": DID, "event_type": "login_attempt", "metadata": {"success": False}}
        for _ in range(6)
    ]})
    body = r.json()
    assert (body["recorded"], body["threats"]) == (6, 1)
    # One call with six events counts as six requests. Billing calls are not counted
    assert await requests_so_far() - before == 6


@pytest.mark.parametrize("bad", [
    {"event_type": "not_a_type"},
    {"event_type": "api_call", "resource": "x" * 513},
    {"event_type": "api_call", "metadata": {"k": "v" * 257}},
    {"event_type": "api_call", "identity_did": ""},
])
async def test_bad_events_are_refused(client, bad):
    key = await _key(client, "acme")
    r = await client.post(
        "/console/adr/events", headers=key, json={"identity_did": DID, **bad}
    )
    assert r.status_code == 422


async def test_caller_cannot_forge_a_gateway_refusal(client):
    key = await _key(client, "acme")
    for _ in range(8):
        await _report(client, key, "api_call", metadata={"refused_by": "policy"})
    assert (await client.get("/console/adr/alerts", headers=key)).json()["total"] == 0


async def test_free_plan_is_refused(client):
    key = await _key(client, "small", trial=False)
    assert (await _report(client, key, "api_call")).status_code == 402


async def test_request_metadata_is_not_stored(client, data_dir):
    key = await _key(client, "acme")
    await _check(client, key, metadata={"note": "CANARY-4417"})
    for file in data_dir.rglob("*"):
        if file.is_file():
            assert b"CANARY-4417" not in file.read_bytes()


async def test_runtime_policies_survive_a_restart(data_dir):
    async with _client(data_dir) as before:
        key = await _key(before, "acme")
        other = await _key(before, "other")
        kept, removed = [
            (await before.post("/console/aarts/policies", headers=key, json={
                "name": name, "blocked_resources": [blocked]})).json()["policy_id"]
            for name, blocked in (("no-payroll", "/payroll*"), ("old", "/crm*"))
        ]
        await before.delete(f"/console/aarts/policies/{removed}", headers=key)
    async with _client(data_dir) as after:
        listed = (await after.get("/console/aarts/policies", headers=key)).json()["policies"]
        assert [p["policy_id"] for p in listed] == [kept]
        assert (await _check(after, key, resource="/payroll/run"))["decision"] == "deny"
        assert (await _check(after, key, resource="/crm"))["decision"] == "allow"
        assert (await after.get("/console/aarts/policies", headers=other)).json()["total"] == 0
