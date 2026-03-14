"""E2E production tests — gateway + policy engine wired together."""

from __future__ import annotations

import json

import httpx
import pytest

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import PolicyEffect
from trusthub.gateway.config import GatewayConfig
from trusthub.gateway.routes.handshake import _bytes_to_hex, _hex_to_bytes
from trusthub.gateway.server import create_gateway
from trusthub.identity.resolver import DIDResolver
from trusthub.policy.engine import PolicyEngine
from trusthub.policy.models import PolicyRule, PolicySet, Role, RoleBinding
from trusthub.policy.store import PolicyStore
from trusthub.transport.handshake import PQuAKEInitiator


@pytest.fixture
def resolver():
    return DIDResolver()


@pytest.fixture
def admin_agent(resolver):
    return TrustAgent.create(
        org="acme", entity_type="human",
        capabilities=["admin:*"],
        resolver=resolver,
    )


@pytest.fixture
def operator_agent(resolver):
    return TrustAgent.create(
        org="acme", entity_type="agent",
        capabilities=["tool:search", "tool:calculator"],
        resolver=resolver,
    )


@pytest.fixture
def restricted_agent(resolver):
    return TrustAgent.create(
        org="external", entity_type="agent",
        capabilities=["tool:search"],
        resolver=resolver,
    )


@pytest.fixture
def rbac_policy():
    return PolicySet(
        default_effect=PolicyEffect.DENY,
        roles={
            "admin": Role(name="admin", capabilities=["*"]),
            "operator": Role(name="operator", capabilities=["tool:*"]),
        },
        bindings=[
            RoleBinding(role="admin", subjects=["did:trusthub:acme:*"]),
            RoleBinding(role="operator", subjects=["entity:agent"]),
        ],
        rules=[
            PolicyRule(name="admin-all", subject="role:admin", effect=PolicyEffect.ALLOW, priority=200),
            PolicyRule(name="operator-tools", subject="role:operator", resource="service:*", effect=PolicyEffect.ALLOW, priority=100),
            PolicyRule(name="deny-external", subject="did:trusthub:external:*", effect=PolicyEffect.DENY, priority=300),
        ],
    )


class TestMultiAgentPolicyEnforcement:
    @pytest.mark.asyncio
    async def test_admin_allowed(self, resolver, admin_agent, rbac_policy):
        app = create_gateway(resolver=resolver, policy_set=rbac_policy)
        signed = admin_agent.sign_message(b"")
        req = {
            "agent_did": admin_agent.did,
            "signature": signed.signature.hex(),
            "algorithm": signed.algorithm,
            "fingerprint": signed.signer_fingerprint,
            "target_service": "admin_panel",
            "body": "",
        }
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post("/proxy/admin_panel/action", json=req)
            # 502 because no upstream — but NOT 403, meaning policy passed
            assert resp.status_code == 502

    @pytest.mark.asyncio
    async def test_external_agent_denied(self, resolver, restricted_agent, rbac_policy):
        app = create_gateway(resolver=resolver, policy_set=rbac_policy)
        signed = restricted_agent.sign_message(b"")
        req = {
            "agent_did": restricted_agent.did,
            "signature": signed.signature.hex(),
            "algorithm": signed.algorithm,
            "fingerprint": signed.signer_fingerprint,
            "target_service": "search",
            "body": "",
        }
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post("/proxy/search/query", json=req)
            assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_operator_allowed_for_services(self, resolver, operator_agent, rbac_policy):
        app = create_gateway(resolver=resolver, policy_set=rbac_policy)
        signed = operator_agent.sign_message(b"")
        req = {
            "agent_did": operator_agent.did,
            "signature": signed.signature.hex(),
            "algorithm": signed.algorithm,
            "fingerprint": signed.signer_fingerprint,
            "target_service": "search",
            "body": "",
        }
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post("/proxy/search/query", json=req)
            # 502 = policy passed, upstream not available
            assert resp.status_code == 502


class TestPolicyStoreIntegration:
    def test_store_to_engine_roundtrip(self, tmp_path):
        store = PolicyStore(path=tmp_path / "policy.db")
        store.add_rule(PolicyRule(name="allow-acme", subject="did:trusthub:acme:*", effect=PolicyEffect.ALLOW))
        store.add_rule(PolicyRule(name="deny-external", subject="did:trusthub:external:*", effect=PolicyEffect.DENY, priority=200))
        store.add_role(Role(name="admin", capabilities=["*"]))
        store.add_binding("admin", "did:trusthub:acme:admin-*")
        store.set_default_effect(PolicyEffect.DENY)

        ps = store.to_policy_set()
        engine = PolicyEngine(ps)

        d1 = engine.evaluate("did:trusthub:acme:agent1", "call", "tool:x")
        assert d1.effect == PolicyEffect.ALLOW

        d2 = engine.evaluate("did:trusthub:external:agent1", "call", "tool:x")
        assert d2.effect == PolicyEffect.DENY

        d3 = engine.evaluate("did:trusthub:other:agent1", "call", "tool:x")
        assert d3.effect == PolicyEffect.DENY  # default

    def test_dynamic_policy_override(self, tmp_path):
        store = PolicyStore(path=tmp_path / "policy.db")
        store.add_rule(PolicyRule(name="allow-all", subject="*", effect=PolicyEffect.ALLOW))

        ps = store.to_policy_set()
        engine = PolicyEngine(ps)

        # Initially allowed
        d = engine.evaluate("did:trusthub:acme:abc", "call", "tool:x")
        assert d.effect == PolicyEffect.ALLOW

        # Add dynamic deny rule
        store.add_rule(PolicyRule(name="deny-specific", subject="did:trusthub:acme:abc", effect=PolicyEffect.DENY, priority=200))
        engine.update_policy(store.to_policy_set())

        # Now denied
        d2 = engine.evaluate("did:trusthub:acme:abc", "call", "tool:x")
        assert d2.effect == PolicyEffect.DENY


class TestHandshakeAndSession:
    @pytest.mark.asyncio
    async def test_handshake_then_check_session(self, resolver):
        agent = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)
        app = create_gateway(resolver=resolver)

        initiator = PQuAKEInitiator(agent.did)
        init_msg = _bytes_to_hex(initiator.create_init())

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Init
            resp1 = await client.post("/sessions/handshake/init", json=init_msg)
            assert resp1.status_code == 200
            response_msg = _hex_to_bytes(resp1.json())

            # Confirm
            gateway_did = response_msg["sender_did"]
            confirm_msg = _bytes_to_hex(initiator.process_response(response_msg, gateway_did))
            resp2 = await client.post("/sessions/handshake/confirm", json=confirm_msg)
            assert resp2.status_code == 200
            session_id = resp2.json()["session_id"]

            # Check session via admin
            resp3 = await client.get("/admin/sessions")
            assert resp3.json()["count"] >= 1

            # Delete session
            resp4 = await client.delete(f"/admin/sessions/{session_id}")
            assert resp4.status_code == 200

            # Session should be gone
            resp5 = await client.get(f"/sessions/{session_id}")
            assert resp5.status_code == 404


class TestAuditTrailIntegrity:
    @pytest.mark.asyncio
    async def test_audit_trail_after_operations(self, resolver, admin_agent):
        policy = PolicySet(
            default_effect=PolicyEffect.ALLOW,
            rules=[PolicyRule(name="allow-all", subject="*", effect=PolicyEffect.ALLOW)],
        )
        app = create_gateway(resolver=resolver, policy_set=policy)

        signed = admin_agent.sign_message(b"test")
        req = {
            "agent_did": admin_agent.did,
            "signature": signed.signature.hex(),
            "algorithm": signed.algorithm,
            "fingerprint": signed.signer_fingerprint,
            "target_service": "svc",
            "body": "test",
        }

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Make some requests
            await client.post("/proxy/svc/action", json=req)
            await client.post("/proxy/svc/other", json=req)

            # Check audit
            resp = await client.get("/admin/audit", params={"limit": 50})
            assert resp.status_code == 200
            data = resp.json()
            assert data["count"] > 0


class TestConcurrentRateLimiting:
    @pytest.mark.asyncio
    async def test_rate_limit_concurrent(self, resolver):
        agent = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)
        policy = PolicySet(
            default_effect=PolicyEffect.ALLOW,
            rules=[PolicyRule(name="allow-all", subject="*", effect=PolicyEffect.ALLOW)],
        )
        config = GatewayConfig(rate_limit_rpm=5)
        app = create_gateway(config=config, resolver=resolver, policy_set=policy)

        signed = agent.sign_message(b"")
        req = {
            "agent_did": agent.did,
            "signature": signed.signature.hex(),
            "algorithm": signed.algorithm,
            "fingerprint": signed.signer_fingerprint,
            "target_service": "svc",
            "body": "",
        }

        statuses = []
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            for _ in range(7):
                resp = await client.post("/proxy/svc/action", json=req)
                statuses.append(resp.status_code)

        # Some should pass (502 = upstream missing), some should be rate limited (429)
        assert 429 in statuses
