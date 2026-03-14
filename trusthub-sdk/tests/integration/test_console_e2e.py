"""End-to-end tests for the Trust Hub Console API."""

import pytest
from httpx import ASGITransport, AsyncClient

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import LedgerEntryType, PolicyEffect
from trusthub.gateway.config import GatewayConfig
from trusthub.gateway.server import create_gateway
from trusthub.identity.resolver import DIDResolver
from trusthub.policy.models import PolicyRule, PolicySet, Role, RoleBinding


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
    app = create_gateway(config=config, resolver=resolver, policy_set=policy_set)
    return app


@pytest.fixture
async def client(gateway_app):
    transport = ASGITransport(app=gateway_app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


# --- Identity API ---

class TestConsoleIdentity:
    @pytest.mark.asyncio
    async def test_list_dids_empty(self, client):
        resp = await client.get("/console/identity/dids")
        assert resp.status_code == 200
        # Gateway creates its own DID, but registry starts empty
        data = resp.json()
        assert "dids" in data

    @pytest.mark.asyncio
    async def test_create_did(self, client):
        resp = await client.post("/console/identity/dids", json={
            "org": "acme",
            "entity_type": "agent",
            "capabilities": ["tool:search"],
            "security_level": 3,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "did" in data
        assert data["entity_type"] == "agent"

    @pytest.mark.asyncio
    async def test_create_and_list(self, client):
        await client.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
        })
        resp = await client.get("/console/identity/dids")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1

    @pytest.mark.asyncio
    async def test_get_did_document(self, client):
        create_resp = await client.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
        })
        did = create_resp.json()["did"]
        resp = await client.get(f"/console/identity/dids/{did}")
        assert resp.status_code == 200
        doc = resp.json()
        assert doc["id"] == did

    @pytest.mark.asyncio
    async def test_get_nonexistent_did(self, client):
        resp = await client.get("/console/identity/dids/did:trusthub:acme:nonexistent")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_deactivate_did(self, client):
        create_resp = await client.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
        })
        did = create_resp.json()["did"]
        resp = await client.put(f"/console/identity/dids/{did}/deactivate")
        assert resp.status_code == 200
        assert resp.json()["status"] == "deactivated"

    @pytest.mark.asyncio
    async def test_identity_stats(self, client):
        await client.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
        })
        resp = await client.get("/console/identity/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1


# --- Policy API ---

class TestConsolePolicy:
    @pytest.mark.asyncio
    async def test_list_rules_empty(self, client):
        resp = await client.get("/console/policy/rules")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_add_rule(self, client):
        resp = await client.post("/console/policy/rules", json={
            "name": "test-rule",
            "subject": "did:trusthub:acme:*",
            "effect": "allow",
            "priority": 100,
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "added"

    @pytest.mark.asyncio
    async def test_add_and_list_rules(self, client):
        await client.post("/console/policy/rules", json={
            "name": "r1", "subject": "*", "effect": "allow",
        })
        resp = await client.get("/console/policy/rules")
        rules = resp.json()["rules"]
        assert any(r["name"] == "r1" for r in rules)

    @pytest.mark.asyncio
    async def test_remove_rule(self, client):
        await client.post("/console/policy/rules", json={
            "name": "r2", "subject": "*", "effect": "deny",
        })
        resp = await client.delete("/console/policy/rules/r2")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_add_role(self, client):
        resp = await client.post("/console/policy/roles", json={
            "name": "admin", "capabilities": ["*"],
        })
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_add_binding(self, client):
        resp = await client.post("/console/policy/bindings", json={
            "role": "admin", "subjects": ["did:trusthub:acme:*"],
        })
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_policy_test(self, client):
        resp = await client.post("/console/policy/test", json={
            "agent_did": "did:trusthub:acme:test",
            "action": "tool_call",
            "resource": "service:search",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "effect" in data

    @pytest.mark.asyncio
    async def test_policy_export(self, client):
        resp = await client.get("/console/policy/export")
        assert resp.status_code == 200
        data = resp.json()
        assert "rules" in data


# --- Audit API ---

class TestConsoleAudit:
    @pytest.mark.asyncio
    async def test_list_audit_entries(self, client):
        resp = await client.get("/console/audit/entries")
        assert resp.status_code == 200
        data = resp.json()
        assert "entries" in data
        # Gateway creation generates audit entries
        assert data["count"] >= 1

    @pytest.mark.asyncio
    async def test_audit_verify(self, client):
        resp = await client.get("/console/audit/verify")
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is True

    @pytest.mark.asyncio
    async def test_audit_stats(self, client):
        resp = await client.get("/console/audit/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "total" in data
        assert "by_action" in data

    @pytest.mark.asyncio
    async def test_audit_export(self, client):
        resp = await client.get("/console/audit/export")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)


# --- Ledger API ---

class TestConsoleLedger:
    @pytest.mark.asyncio
    async def test_list_entries_empty(self, client):
        resp = await client.get("/console/ledger/entries")
        assert resp.status_code == 200
        assert resp.json()["count"] == 0

    @pytest.mark.asyncio
    async def test_ledger_verify_empty(self, client):
        resp = await client.get("/console/ledger/verify")
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is True

    @pytest.mark.asyncio
    async def test_merkle_root_empty(self, client):
        resp = await client.get("/console/ledger/merkle-root")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_trust_score(self, client):
        resp = await client.get("/console/ledger/scores/did:trusthub:acme:test")
        assert resp.status_code == 200
        data = resp.json()
        assert "score" in data

    @pytest.mark.asyncio
    async def test_credentials_empty(self, client):
        resp = await client.get("/console/ledger/credentials")
        assert resp.status_code == 200
        assert resp.json()["count"] == 0

    @pytest.mark.asyncio
    async def test_delegations_empty(self, client):
        resp = await client.get("/console/ledger/delegations")
        assert resp.status_code == 200
        assert resp.json()["count"] == 0


# --- Organization API ---

class TestConsoleOrganization:
    @pytest.mark.asyncio
    async def test_list_orgs_empty(self, client):
        resp = await client.get("/console/org")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_create_and_list_orgs(self, client):
        await client.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
        })
        resp = await client.get("/console/org")
        orgs = resp.json()["organizations"]
        assert any(o["org_id"] == "acme" for o in orgs)

    @pytest.mark.asyncio
    async def test_org_dids(self, client):
        await client.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
        })
        resp = await client.get("/console/org/acme/dids")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1

    @pytest.mark.asyncio
    async def test_org_stats(self, client):
        await client.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
        })
        resp = await client.get("/console/org/acme/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_dids"] >= 1


# --- Full Workflow ---

class TestConsoleFullWorkflow:
    @pytest.mark.asyncio
    async def test_identity_to_policy_to_audit(self, client):
        # 1. Create a DID
        resp = await client.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
            "capabilities": ["tool:search"],
        })
        did = resp.json()["did"]

        # 2. Add a policy rule
        await client.post("/console/policy/rules", json={
            "name": "allow-acme",
            "subject": "did:trusthub:acme:*",
            "effect": "allow",
        })

        # 3. Test the policy
        resp = await client.post("/console/policy/test", json={
            "agent_did": did,
            "action": "tool_call",
            "resource": "service:search",
        })
        assert resp.json()["effect"] == "allow"

        # 4. Verify audit trail grew
        resp = await client.get("/console/audit/entries")
        assert resp.json()["count"] >= 1

        # 5. Check org stats
        resp = await client.get("/console/org/acme/stats")
        assert resp.json()["total_dids"] >= 1
