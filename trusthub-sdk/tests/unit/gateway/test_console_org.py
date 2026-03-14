"""Tests for console organization management API routes."""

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


async def test_list_orgs_empty(client):
    resp = await client.get("/console/org")
    assert resp.status_code == 200


async def test_list_orgs_empty_has_organizations(client):
    resp = await client.get("/console/org")
    data = resp.json()
    assert "organizations" in data


async def test_create_and_list_orgs(client):
    await _create_did(client, org="acme")
    resp = await client.get("/console/org")
    data = resp.json()
    org_ids = [o["org_id"] for o in data["organizations"]]
    assert "acme" in org_ids


async def test_org_dids(client):
    await _create_did(client, org="widgets")
    resp = await client.get("/console/org/widgets/dids")
    assert resp.status_code == 200
    data = resp.json()
    assert "dids" in data


async def test_org_dids_has_total(client):
    await _create_did(client, org="widgets")
    resp = await client.get("/console/org/widgets/dids")
    data = resp.json()
    assert "total" in data
    assert data["total"] >= 1


async def test_org_stats(client):
    await _create_did(client, org="corp")
    resp = await client.get("/console/org/corp/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_dids" in data
    assert data["total_dids"] >= 1


async def test_get_federation_config_default(client):
    resp = await client.get("/console/org/anyorg/federation")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "not_configured"


async def test_set_and_get_federation_config(client):
    await client.put(
        "/console/org/myorg/federation",
        json={"trusted_orgs": ["partner1", "partner2"], "trust_mode": "federated"},
    )
    resp = await client.get("/console/org/myorg/federation")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "active"
    assert "partner1" in data["trusted_orgs"]
    assert data["trust_mode"] == "federated"
