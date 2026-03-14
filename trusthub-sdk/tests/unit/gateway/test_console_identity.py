"""Tests for console identity management API routes."""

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

async def _create_did(client: AsyncClient, org: str = "testorg", **kwargs):
    payload = {"org": org, **kwargs}
    return await client.post("/console/identity/dids", json=payload)


# ── tests ────────────────────────────────────────────────────────────────


async def test_list_dids_empty(client):
    resp = await client.get("/console/identity/dids")
    assert resp.status_code == 200
    data = resp.json()
    assert "dids" in data
    assert "total" in data


async def test_create_did_basic(client):
    resp = await _create_did(client)
    assert resp.status_code == 200
    data = resp.json()
    assert "did" in data
    assert isinstance(data["did"], str)


async def test_create_did_with_capabilities(client):
    resp = await _create_did(client, capabilities=["tool:search", "tool:code"])
    assert resp.status_code == 200
    data = resp.json()
    assert "did" in data


async def test_create_did_with_security_level(client):
    resp = await _create_did(client, security_level=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data["security_level"] == 5


async def test_create_and_list(client):
    await _create_did(client)
    resp = await client.get("/console/identity/dids")
    data = resp.json()
    assert data["total"] >= 1


async def test_get_did_document(client):
    create_resp = await _create_did(client)
    did = create_resp.json()["did"]
    resp = await client.get(f"/console/identity/dids/{did}")
    assert resp.status_code == 200


async def test_get_did_document_has_id(client):
    create_resp = await _create_did(client)
    did = create_resp.json()["did"]
    resp = await client.get(f"/console/identity/dids/{did}")
    doc = resp.json()
    assert doc["id"] == did


async def test_get_nonexistent_did(client):
    resp = await client.get("/console/identity/dids/did:trusthub:unknown:nonexistent")
    assert resp.status_code == 404


async def test_deactivate_did(client):
    create_resp = await _create_did(client)
    did = create_resp.json()["did"]
    resp = await client.put(f"/console/identity/dids/{did}/deactivate")
    assert resp.status_code == 200
    assert resp.json()["status"] == "deactivated"


async def test_deactivate_nonexistent_did(client):
    resp = await client.put(
        "/console/identity/dids/did:trusthub:unknown:nonexistent/deactivate"
    )
    assert resp.status_code == 404


async def test_identity_stats(client):
    await _create_did(client)
    resp = await client.get("/console/identity/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data
    assert data["total"] >= 1


async def test_identity_stats_by_type(client):
    """Stats response includes a by_org breakdown."""
    await _create_did(client, org="acme")
    resp = await client.get("/console/identity/stats")
    data = resp.json()
    assert "by_org" in data
    assert isinstance(data["by_org"], dict)


async def test_create_multiple_orgs(client):
    await _create_did(client, org="alpha")
    await _create_did(client, org="beta")
    resp = await client.get("/console/identity/stats")
    data = resp.json()
    assert data["total"] >= 2
    assert "alpha" in data["by_org"]
    assert "beta" in data["by_org"]


async def test_create_did_default_entity_type(client):
    resp = await _create_did(client)
    data = resp.json()
    assert data["entity_type"] == "agent"
