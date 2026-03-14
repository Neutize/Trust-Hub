"""Tests for console ledger viewer API routes."""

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


async def test_list_entries_empty(client):
    resp = await client.get("/console/ledger/entries")
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 0


async def test_ledger_verify_empty(client):
    resp = await client.get("/console/ledger/verify")
    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is True


async def test_merkle_root_empty(client):
    resp = await client.get("/console/ledger/merkle-root")
    assert resp.status_code == 200


async def test_trust_score(client):
    resp = await client.get("/console/ledger/scores/did:trusthub:test:agent1")
    assert resp.status_code == 200
    data = resp.json()
    assert "score" in data


async def test_trust_score_default_zero(client):
    resp = await client.get("/console/ledger/scores/did:trusthub:test:unknown")
    data = resp.json()
    assert data["score"] == 0


async def test_credentials_empty(client):
    resp = await client.get("/console/ledger/credentials")
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 0


async def test_delegations_empty(client):
    resp = await client.get("/console/ledger/delegations")
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 0


async def test_ledger_entries_has_entries(client):
    resp = await client.get("/console/ledger/entries")
    data = resp.json()
    assert "entries" in data


async def test_ledger_verify_has_count(client):
    resp = await client.get("/console/ledger/verify")
    data = resp.json()
    assert "count" in data


async def test_merkle_root_has_root(client):
    resp = await client.get("/console/ledger/merkle-root")
    data = resp.json()
    assert "merkle_root" in data
