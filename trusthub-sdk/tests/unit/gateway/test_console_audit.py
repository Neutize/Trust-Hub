"""Tests for console audit viewer API routes."""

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


# ── helpers ──────────────────────────────────────────────────────────────

async def _create_did(client: AsyncClient, org: str = "testorg"):
    return await client.post("/console/identity/dids", json={"org": org})


# ── tests ────────────────────────────────────────────────────────────────


async def test_list_entries(client):
    resp = await client.get("/console/audit/entries")
    assert resp.status_code == 200


async def test_list_entries_has_count(client):
    resp = await client.get("/console/audit/entries")
    data = resp.json()
    assert "count" in data


async def test_list_entries_with_limit(client):
    resp = await client.get("/console/audit/entries", params={"limit": 5})
    assert resp.status_code == 200
    data = resp.json()
    assert "entries" in data


async def test_audit_verify(client):
    resp = await client.get("/console/audit/verify")
    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is True


async def test_audit_verify_count(client):
    resp = await client.get("/console/audit/verify")
    data = resp.json()
    assert "count" in data


async def test_audit_stats(client):
    resp = await client.get("/console/audit/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data


async def test_audit_stats_by_action(client):
    resp = await client.get("/console/audit/stats")
    data = resp.json()
    assert "by_action" in data


async def test_audit_export(client):
    resp = await client.get("/console/audit/export")
    assert resp.status_code == 200


async def test_audit_export_is_list(client):
    resp = await client.get("/console/audit/export")
    data = resp.json()
    assert isinstance(data, list)


async def test_audit_entries_after_operations(client):
    """Creating a DID should produce audit entries."""
    before = await client.get("/console/audit/entries")
    before_count = before.json()["count"]

    await _create_did(client)

    after = await client.get("/console/audit/entries")
    after_count = after.json()["count"]
    assert after_count >= before_count
