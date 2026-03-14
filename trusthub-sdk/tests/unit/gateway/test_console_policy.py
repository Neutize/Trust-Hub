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
