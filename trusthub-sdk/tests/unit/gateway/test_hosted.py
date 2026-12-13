"""Tests for the hosted gateway: sign-in, organization separation and plan limits."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from trusthub.billing.models import TIER_LIMITS, BillingTier
from trusthub.gateway.config import GatewayConfig
from trusthub.gateway.hosted import PUBLIC_ROUTES, create_hosted_gateway
from trusthub.gateway.server import create_gateway

SERVICE = {"Authorization": "Bearer test-service-token"}


def _client(app) -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture
def gateway(tmp_path):
    return create_hosted_gateway(service_token="test-service-token", data_dir=tmp_path / "data")


@pytest.fixture
async def client(gateway):
    async with _client(gateway) as c:
        yield c


async def _sign_up(client, org, trial=False) -> dict[str, str]:
    r = await client.post(
        "/console/billing/signup",
        json={"org_id": org, "start_trial": trial, "client_id": org},
        headers=SERVICE,
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['api_key']}"}


def _all_routes(tmp_path):
    """Every method and path the gateway really serves."""
    app = create_gateway(
        GatewayConfig(**{
            f: tmp_path / f"routes-{f}.db"
            for f in (
                "audit_path", "registry_path", "ledger_path", "policy_db_path",
                "adr_path", "skill_registry_path", "beacon_path",
            )
        })
    )
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            yield method.upper(), path


# ── Sign-in ─────────────────────────────────────────────────────────────────


async def test_every_private_route_refuses_a_caller_without_a_key(client, tmp_path):
    checked = 0
    for method, template in _all_routes(tmp_path):
        if (method, template) in PUBLIC_ROUTES:
            continue
        path = template.replace("{", "").replace("}", "")
        for headers in ({}, {"Authorization": "Bearer th_live_wrong"}, {"X-API-Key": "nope"}):
            r = await client.request(method, path, headers=headers)
            assert r.status_code == 401, f"{method} {path} answered {r.status_code}"
        checked += 1
    assert checked > 80


async def test_public_routes_stay_open(client):
    for method, path in PUBLIC_ROUTES:
        assert (await client.request(method, path)).status_code == 200


async def test_both_documented_key_headers_work(client):
    headers = await _sign_up(client, "acme")
    key = headers["Authorization"].removeprefix("Bearer ")
    for h in (headers, {"X-API-Key": key}):
        r = await client.get("/console/billing/session", headers=h)
        assert r.json()["org_id"] == "acme"


async def test_revoked_key_stops_working(client):
    headers = await _sign_up(client, "acme")
    second = (await client.post("/console/billing/keys", json={}, headers=headers)).json()
    r = await client.delete(f"/console/billing/keys/{second['key_id']}", headers=headers)
    assert r.json()["status"] == "revoked"
    r = await client.get("/console/identity/dids", headers={"X-API-Key": second["api_key"]})
    assert r.status_code == 401


async def test_last_key_cannot_be_revoked(client):
    headers = await _sign_up(client, "acme")
    keys = (await client.get("/console/billing/keys", headers=headers)).json()["keys"]
    r = await client.delete(f"/console/billing/keys/{keys[0]['key_id']}", headers=headers)
    assert r.status_code == 409


async def test_service_routes_stay_closed_without_a_configured_token(tmp_path):
    async with _client(create_hosted_gateway(data_dir=tmp_path)) as c:
        for token in ("", "Bearer ", "Bearer test-service-token"):
            r = await c.post(
                "/console/billing/subscription",
                json={"org_id": "acme", "tier": "enterprise"},
                headers={"Authorization": token},
            )
            assert r.status_code == 401


# ── Organization separation ─────────────────────────────────────────────────


async def test_orgs_cannot_see_each_others_data(client):
    acme, rival = await _sign_up(client, "acme"), await _sign_up(client, "rival")
    r = await client.post(
        "/console/identity/dids", json={"org": "acme", "entity_type": "agent"}, headers=acme
    )
    assert r.status_code == 200, r.text
    did = r.json()["did"]

    assert (await client.get("/console/identity/dids", headers=acme)).json()["total"] == 1
    assert (await client.get("/console/identity/dids", headers=rival)).json()["total"] == 0
    assert (await client.get(f"/console/identity/dids/{did}", headers=rival)).status_code == 404
    r = await client.get("/console/org/acme/dids", headers=rival)
    assert r.json()["total"] == 0


async def test_orgs_do_not_share_policy(client):
    acme, rival = await _sign_up(client, "acme"), await _sign_up(client, "rival")
    before = (await client.get("/console/policy/rules", headers=rival)).json()
    r = await client.post(
        "/console/policy/rules",
        json={"name": "acme-only", "subject": "*", "effect": "deny"},
        headers=acme,
    )
    assert r.status_code == 200, r.text
    assert "acme-only" in (await client.get("/console/policy/rules", headers=acme)).text
    assert (await client.get("/console/policy/rules", headers=rival)).json() == before


async def test_key_cannot_act_on_another_orgs_billing(client):
    await _sign_up(client, "acme")
    rival = await _sign_up(client, "rival")
    calls = [
        ("GET", "/console/billing/keys?org_id=acme", None),
        ("POST", "/console/billing/keys", {"org_id": "acme"}),
        ("GET", "/console/billing/subscription/acme", None),
        ("GET", "/console/billing/usage/acme", None),
        ("POST", "/console/billing/subscription", {"org_id": "rival", "tier": "enterprise"}),
        ("POST", "/console/billing/signup", {"org_id": "another"}),
        ("GET", "/console/billing/stats", None),
    ]
    for method, path, body in calls:
        r = await client.request(method, path, json=body, headers=rival)
        assert r.status_code == 403, f"{method} {path} answered {r.status_code}"


async def test_key_cannot_revoke_another_orgs_key(client):
    acme, rival = await _sign_up(client, "acme"), await _sign_up(client, "rival")
    await client.post("/console/billing/keys", json={}, headers=acme)
    keys = (await client.get("/console/billing/keys", headers=acme)).json()["keys"]
    r = await client.delete(f"/console/billing/keys/{keys[0]['key_id']}", headers=rival)
    assert r.json()["status"] == "not_found"
    keys = (await client.get("/console/billing/keys", headers=acme)).json()["keys"]
    assert not any(k["revoked"] for k in keys)


async def test_org_header_cannot_borrow_another_orgs_plan(client, gateway):
    await _sign_up(client, "payer")
    gateway._key_manager.save_subscription(
        "payer", BillingTier.PRO, stripe_subscription_id="sub_1"
    )
    rival = await _sign_up(client, "rival")
    r = await client.get("/console/rwa/subscription", headers={**rival, "x-org-id": "payer"})
    assert r.json().get("access") != "paid"


async def test_data_survives_a_restart(tmp_path):
    async with _client(create_hosted_gateway("test-service-token", tmp_path)) as c:
        acme = await _sign_up(c, "acme")
        did = (
            await c.post(
                "/console/identity/dids",
                json={"org": "acme", "entity_type": "agent"},
                headers=acme,
            )
        ).json()["did"]
    async with _client(create_hosted_gateway("test-service-token", tmp_path)) as c:
        assert (await c.get(f"/console/identity/dids/{did}", headers=acme)).status_code == 200


async def test_storage_status_is_reported(tmp_path):
    for data_dir, expected in ((tmp_path, True), (None, False)):
        async with _client(create_hosted_gateway("test-service-token", data_dir)) as c:
            headers = await _sign_up(c, "acme")
            session = (await c.get("/console/billing/session", headers=headers)).json()
            assert session["persistent_storage"] is expected


# ── Sign-up ─────────────────────────────────────────────────────────────────


async def test_org_name_can_only_be_taken_once(client):
    await _sign_up(client, "acme")
    r = await client.post("/console/billing/signup", json={"org_id": "acme"}, headers=SERVICE)
    assert r.status_code == 409


@pytest.mark.parametrize("org", ["", "a", "Acme", "../acme", "acme/x", "a:b", "-acme", "x" * 41])
async def test_bad_org_names_are_refused(client, org):
    r = await client.post("/console/billing/signup", json={"org_id": org}, headers=SERVICE)
    assert r.status_code == 422


async def test_signups_from_one_client_are_limited(client):
    codes = []
    for i in range(6):
        r = await client.post(
            "/console/billing/signup",
            json={"org_id": f"org-{i}", "client_id": "same"},
            headers=SERVICE,
        )
        codes.append(r.status_code)
    assert codes == [200] * 5 + [429]


# ── Plans ───────────────────────────────────────────────────────────────────


async def test_paid_modules_open_with_payment_and_close_on_cancel(client):
    acme = await _sign_up(client, "acme")
    paid = ["/console/adr/stats", "/console/aarts/policies", "/console/beacon/stats",
            "/console/audit/export", "/console/org/acme/federation"]
    for path in paid:
        assert (await client.get(path, headers=acme)).status_code == 402, path

    async def report(status):
        r = await client.post(
            "/console/billing/subscription",
            json={"org_id": "acme", "tier": "pro", "status": status,
                  "stripe_subscription_id": "sub_1", "stripe_customer_id": "cus_1"},
            headers=SERVICE,
        )
        assert r.status_code == 200, r.text

    await report("active")
    for path in paid:
        assert (await client.get(path, headers=acme)).status_code == 200, path
    await report("canceled")
    for path in paid:
        assert (await client.get(path, headers=acme)).status_code == 402, path


async def test_rate_limit_applies_but_billing_stays_reachable(client):
    acme = await _sign_up(client, "acme")
    limit = TIER_LIMITS[BillingTier.FREE].requests_per_minute
    codes = [
        (await client.get("/console/identity/stats", headers=acme)).status_code
        for _ in range(limit + 1)
    ]
    assert codes == [200] * limit + [429]
    assert (await client.get("/console/billing/session", headers=acme)).status_code == 200


async def test_usage_is_counted(client):
    acme = await _sign_up(client, "acme")
    await client.post(
        "/console/identity/dids", json={"org": "acme", "entity_type": "agent"}, headers=acme
    )
    totals = (await client.get("/console/billing/usage/acme", headers=acme)).json()["totals"]
    assert totals["total_requests"] == 1
    assert totals["total_dids_created"] == 1


async def test_did_limit(client, monkeypatch):
    monkeypatch.setattr(TIER_LIMITS[BillingTier.FREE], "max_dids", 1)
    acme = await _sign_up(client, "acme")
    body = {"org": "acme", "entity_type": "agent"}
    assert (await client.post("/console/identity/dids", json=body, headers=acme)).status_code == 200
    assert (await client.post("/console/identity/dids", json=body, headers=acme)).status_code == 402


async def test_invalid_tier_is_a_client_error(client):
    r = await client.post(
        "/console/billing/subscription", json={"org_id": "acme", "tier": "gold"}, headers=SERVICE
    )
    assert r.status_code == 422
