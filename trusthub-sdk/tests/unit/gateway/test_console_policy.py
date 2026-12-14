"""Tests for console policy management API routes."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from trusthub.constants import PolicyEffect
from trusthub.gateway.config import GatewayConfig
from trusthub.gateway.server import create_gateway
from trusthub.identity.resolver import DIDResolver
from trusthub.policy.models import PolicyRule, PolicySet


@pytest.fixture
def gateway_app(tmp_path):
    resolver = DIDResolver()
    policy_set = PolicySet(
        default_effect=PolicyEffect.ALLOW,
        rules=[PolicyRule(name="default-allow", subject="*", effect=PolicyEffect.ALLOW)],
    )
    config = GatewayConfig(
        audit_path=tmp_path / "audit.db",
        registry_path=tmp_path / "registry.db",
        ledger_path=tmp_path / "ledger.db",
        policy_db_path=tmp_path / "policy.db",
    )
    return create_gateway(config=config, resolver=resolver, policy_set=policy_set)


@pytest.fixture
async def client(gateway_app):
    transport = ASGITransport(app=gateway_app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


# ── tests ────────────────────────────────────────────────────────────────


async def test_list_rules_initially(client):
    resp = await client.get("/console/policy/rules")
    assert resp.status_code == 200
    data = resp.json()
    assert "rules" in data


async def test_add_rule(client):
    resp = await client.post(
        "/console/policy/rules",
        json={"name": "test-rule", "subject": "did:trusthub:acme:*", "effect": "allow"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "added"


async def test_add_rule_with_priority(client):
    resp = await client.post(
        "/console/policy/rules",
        json={
            "name": "priority-rule",
            "subject": "*",
            "effect": "deny",
            "priority": 50,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["rule"]["priority"] == 50


async def test_add_and_list_rules(client):
    await client.post(
        "/console/policy/rules",
        json={"name": "my-rule", "subject": "did:trusthub:acme:*"},
    )
    resp = await client.get("/console/policy/rules")
    names = [r["name"] for r in resp.json()["rules"]]
    assert "my-rule" in names


async def test_remove_rule(client):
    await client.post(
        "/console/policy/rules",
        json={"name": "to-remove", "subject": "*"},
    )
    resp = await client.delete("/console/policy/rules/to-remove")
    assert resp.status_code == 200
    assert resp.json()["status"] == "removed"


async def test_remove_nonexistent_rule(client):
    resp = await client.delete("/console/policy/rules/no-such-rule")
    assert resp.status_code == 200


async def test_add_role(client):
    resp = await client.post(
        "/console/policy/roles",
        json={"name": "admin", "capabilities": ["tool:manage"]},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "added"


async def test_list_roles(client):
    await client.post(
        "/console/policy/roles",
        json={"name": "viewer", "capabilities": ["tool:read"]},
    )
    resp = await client.get("/console/policy/roles")
    assert resp.status_code == 200
    assert "roles" in resp.json()


async def test_add_binding(client):
    await client.post(
        "/console/policy/roles",
        json={"name": "operator", "capabilities": ["tool:run"]},
    )
    resp = await client.post(
        "/console/policy/bindings",
        json={"role": "operator", "subjects": ["did:trusthub:acme:agent1"]},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "added"


async def test_list_bindings(client):
    resp = await client.get("/console/policy/bindings")
    assert resp.status_code == 200
    assert "bindings" in resp.json()


async def test_remove_binding(client):
    await client.post(
        "/console/policy/roles",
        json={"name": "temp-role", "capabilities": []},
    )
    await client.post(
        "/console/policy/bindings",
        json={"role": "temp-role", "subjects": ["did:trusthub:acme:agent1"]},
    )
    resp = await client.request(
        "DELETE",
        "/console/policy/bindings",
        json={"role": "temp-role", "subjects": ["did:trusthub:acme:agent1"]},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "removed"


async def test_policy_test_allow(client):
    resp = await client.post(
        "/console/policy/test",
        json={"agent_did": "did:trusthub:acme:agent1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "effect" in data


async def test_policy_test_default_allow(client):
    """With default-allow policy, test should return allow."""
    resp = await client.post(
        "/console/policy/test",
        json={"agent_did": "did:trusthub:acme:agent1", "action": "*", "resource": "*"},
    )
    data = resp.json()
    assert data["effect"] == "allow"


async def test_policy_export(client):
    resp = await client.get("/console/policy/export")
    assert resp.status_code == 200
    data = resp.json()
    assert "rules" in data


async def test_policy_export_has_default_effect(client):
    resp = await client.get("/console/policy/export")
    data = resp.json()
    assert "default_effect" in data


async def test_add_deny_rule_and_test(client):
    await client.post(
        "/console/policy/rules",
        json={
            "name": "deny-acme",
            "subject": "did:trusthub:acme:blocked",
            "effect": "deny",
            "priority": 1,
        },
    )
    resp = await client.post(
        "/console/policy/test",
        json={"agent_did": "did:trusthub:acme:blocked"},
    )
    data = resp.json()
    assert data["effect"] == "deny"


# ── rules decide what an agent may do ────────────────────────────────────


READ_ONLY = [
    {"name": "rest", "subject": "*", "effect": "ALLOW", "priority": 0},
    {"name": "prod", "subject": "*", "resource": "db:prod*", "effect": "DENY", "priority": 200},
    {"name": "prod-read", "subject": "*", "action": "read", "resource": "db:prod*",
     "effect": "ALLOW", "priority": 300},
]


async def _check(client, action, resource, did="did:trusthub:acme:a1", entity_type="agent"):
    resp = await client.post("/console/aarts/check", json={
        "identity_did": did, "entity_type": entity_type, "action": action, "resource": resource,
    })
    assert resp.status_code == 200
    return resp.json()


async def _add(client, *rules):
    for rule in rules:
        assert (await client.post("/console/policy/rules", json=rule)).status_code == 200


async def test_no_rules_changes_nothing(client):
    assert (await _check(client, "delete", "db:prod"))["decision"] == "allow"


async def test_read_only_production(client):
    await _add(client, *READ_ONLY)
    assert (await _check(client, "read", "db:prod"))["decision"] == "allow"
    assert (await _check(client, "delete", "db:staging"))["decision"] == "allow"
    refused = await _check(client, "delete", "db:prod")
    assert refused["decision"] == "deny"
    assert "'prod'" in refused["reason"]


@pytest.mark.parametrize("action,resource", [
    ("DELETE", "DB:PROD"), ("delete", "db:pro%64"), ("read ", "db:prod"), ("Read", "db:prod"),
    ("delete", "db:prod\u200b"), ("read\n", "db:prod"), ("read%0A", "db:prod"), ("", "db:prod"),
    ("delete", "\uff44\uff42:prod"),
])
async def test_other_spellings_do_not_avoid_a_rule(client, action, resource):
    await _add(client, *READ_ONLY)
    assert (await _check(client, action, resource))["decision"] == "deny"


async def test_once_there_is_a_rule_the_rest_is_refused(client):
    await _add(client, {"name": "r", "subject": "*", "action": "read", "effect": "allow"})
    assert (await _check(client, "read", "x"))["decision"] == "allow"
    refused = await _check(client, "write", "x")
    assert refused["decision"] == "deny"
    assert "no rule allows it" in refused["reason"]


async def test_rule_for_one_agent(client):
    await _add(client, READ_ONLY[0], {
        "name": "one", "subject": "did:trusthub:acme:a1", "action": "pay*", "effect": "deny",
    })
    assert (await _check(client, "pay:send", "bank"))["decision"] == "deny"
    assert (await _check(client, "pay:send", "bank", did="did:trusthub:acme:b"))["decision"] == "allow"


@pytest.mark.parametrize("claimed", ["agent", "human", "orchestrator"])
async def test_claiming_to_be_a_person_does_not_avoid_a_rule_for_agents(client, claimed):
    await _add(client, READ_ONLY[0], {
        "name": "agents", "subject": "entity:agent", "action": "pay", "effect": "deny",
    })
    assert (await _check(client, "pay", "bank", entity_type=claimed))["decision"] == "deny"


async def test_audit_only_rule_allows(client):
    await _add(client, {"name": "a", "subject": "*", "effect": "AUDIT_ONLY"})
    assert (await _check(client, "read", "x"))["decision"] == "allow"


async def test_unknown_effect_is_a_clear_error(client):
    resp = await client.post(
        "/console/policy/rules", json={"name": "r", "subject": "*", "effect": "maybe"}
    )
    assert resp.status_code == 422


async def test_dry_run_gives_the_same_answer_as_a_real_check(client):
    await _add(client, *READ_ONLY, {
        "name": "agents", "subject": "entity:agent", "action": "pay", "effect": "deny",
    })
    for action, resource in [("read", "db:prod"), ("delete", "db:prod"), ("pay", "x"), ("y", "x")]:
        dry = (await client.post("/console/policy/test", json={
            "agent_did": "did:trusthub:acme:a1", "action": action, "resource": resource,
        })).json()
        assert dry["effect"] == (await _check(client, action, resource))["decision"]


async def test_rules_still_decide_after_a_restart(client, tmp_path):
    await _add(client, *READ_ONLY)
    config = GatewayConfig(
        audit_path=tmp_path / "audit.db",
        registry_path=tmp_path / "registry.db",
        ledger_path=tmp_path / "ledger.db",
        policy_db_path=tmp_path / "policy.db",
    )
    again = ASGITransport(app=create_gateway(config=config))
    async with AsyncClient(transport=again, base_url="http://test") as c:
        assert (await _check(c, "delete", "db:prod"))["decision"] == "deny"
        assert (await _check(c, "read", "db:prod"))["decision"] == "allow"


async def test_a_rule_named_after_a_path_can_be_removed(client):
    await _add(client, {"name": "read files/*", "subject": "*", "effect": "deny"})
    resp = await client.delete("/console/policy/rules/read%20files%2F%2A")
    assert resp.status_code == 200
    assert (await client.get("/console/policy/rules")).json()["rules"] == []


async def test_removing_the_last_rule_does_not_allow_everything(client):
    assert (await client.get("/console/policy/rules")).json()["default_effect"] == "allow"
    await _add(client, {"name": "r", "subject": "*", "effect": "deny"})
    await client.delete("/console/policy/rules/r")
    assert (await client.get("/console/policy/rules")).json()["default_effect"] == "deny"
    assert (await _check(client, "read", "x"))["decision"] == "deny"
