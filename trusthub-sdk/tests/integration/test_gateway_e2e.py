"""End-to-end gateway tests using httpx AsyncClient."""

from __future__ import annotations

import pytest
import httpx

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import PolicyEffect
from trusthub.gateway.config import GatewayConfig, ServiceRegistration
from trusthub.gateway.server import create_gateway
from trusthub.identity.resolver import DIDResolver
from trusthub.policy.models import PolicyRule, PolicySet, RoleBinding
from trusthub.gateway.routes.handshake import _bytes_to_hex, _hex_to_bytes
from trusthub.transport.handshake import PQuAKEInitiator


@pytest.fixture
def resolver():
    return DIDResolver()


@pytest.fixture
def agent(resolver):
    return TrustAgent.create(
        org="acme", entity_type="agent",
        capabilities=["tool:search"],
        resolver=resolver,
    )


@pytest.fixture
def allow_all_policy():
    return PolicySet(
        default_effect=PolicyEffect.ALLOW,
        rules=[PolicyRule(name="allow-all", subject="*", effect=PolicyEffect.ALLOW)],
    )


@pytest.fixture
def deny_all_policy():
    return PolicySet(
        default_effect=PolicyEffect.DENY,
        rules=[],
    )


@pytest.fixture
def app(resolver, allow_all_policy):
    config = GatewayConfig()
    return create_gateway(config=config, resolver=resolver, policy_set=allow_all_policy)


@pytest.fixture
def deny_app(resolver, deny_all_policy):
    config = GatewayConfig()
    return create_gateway(config=config, resolver=resolver, policy_set=deny_all_policy)


@pytest.fixture
def rate_limited_app(resolver, allow_all_policy):
    config = GatewayConfig(rate_limit_rpm=3)
    return create_gateway(config=config, resolver=resolver, policy_set=allow_all_policy)


class TestHealthEndpoints:
    @pytest.mark.asyncio
    async def test_health(self, app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/health")
            assert resp.status_code == 200
            data = resp.json()
            assert data["status"] == "ok"
            assert "version" in data

    @pytest.mark.asyncio
    async def test_ready(self, app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/ready")
            assert resp.status_code == 200
            assert resp.json()["status"] == "ready"


class TestHandshakeEndpoints:
    @pytest.mark.asyncio
    async def test_handshake_init(self, app, agent):
        initiator = PQuAKEInitiator(agent.did)
        init_msg = _bytes_to_hex(initiator.create_init())

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post("/sessions/handshake/init", json=init_msg)
            assert resp.status_code == 200
            data = resp.json()
            assert "ephemeral_kem_public_key" in data
            assert data["type"] == "handshake_response"

    @pytest.mark.asyncio
    async def test_full_handshake_over_http(self, app, agent):
        initiator = PQuAKEInitiator(agent.did)
        init_msg = _bytes_to_hex(initiator.create_init())

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            # Step 1-2: Init
            resp1 = await client.post("/sessions/handshake/init", json=init_msg)
            assert resp1.status_code == 200
            response_msg = resp1.json()

            # Step 3: Agent processes response — decode hex back to bytes
            response_decoded = _hex_to_bytes(response_msg)
            gateway_did = response_decoded["sender_did"]
            confirm_msg = initiator.process_response(response_decoded, gateway_did)

            # Step 4: Confirm — hex-encode bytes for JSON
            resp2 = await client.post("/sessions/handshake/confirm", json=_bytes_to_hex(confirm_msg))
            assert resp2.status_code == 200
            data = resp2.json()
            assert data["status"] == "established"

            # Verify session exists
            session_id = data["session_id"]
            resp3 = await client.get(f"/sessions/{session_id}")
            assert resp3.status_code == 200

    @pytest.mark.asyncio
    async def test_session_not_found(self, app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/sessions/nonexistent")
            assert resp.status_code == 404


class TestAdminEndpoints:
    @pytest.mark.asyncio
    async def test_list_sessions_empty(self, app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/admin/sessions")
            assert resp.status_code == 200
            assert resp.json()["count"] == 0

    @pytest.mark.asyncio
    async def test_list_services(self, app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/admin/services")
            assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_query_audit(self, app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/admin/audit")
            assert resp.status_code == 200
            assert "entries" in resp.json()

    @pytest.mark.asyncio
    async def test_cleanup_sessions(self, app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post("/admin/sessions/cleanup")
            assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_delete_session_not_found(self, app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.delete("/admin/sessions/nonexistent")
            assert resp.status_code == 404


class TestProxyEndpoint:
    def _sign_request(self, agent, body_str=""):
        """Helper to create a signed proxy request body."""
        signed = agent.sign_message(body_str.encode())
        return {
            "agent_did": agent.did,
            "signature": signed.signature.hex(),
            "algorithm": signed.algorithm,
            "fingerprint": signed.signer_fingerprint,
            "target_service": "test_svc",
            "target_path": "/action",
            "method": "POST",
            "body": body_str,
        }

    @pytest.mark.asyncio
    async def test_proxy_unknown_service(self, app, agent):
        req_body = self._sign_request(agent, "hello")
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post("/proxy/unknown_svc/action", json=req_body)
            assert resp.status_code == 502  # upstream error

    @pytest.mark.asyncio
    async def test_proxy_policy_deny(self, deny_app, agent):
        req_body = self._sign_request(agent, "hello")
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=deny_app), base_url="http://test"
        ) as client:
            resp = await client.post("/proxy/test_svc/action", json=req_body)
            assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_proxy_rate_limit(self, rate_limited_app, agent):
        req_body = self._sign_request(agent, "hello")
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=rate_limited_app), base_url="http://test"
        ) as client:
            # First 3 should pass (but hit 502 since no upstream)
            for _ in range(3):
                resp = await client.post("/proxy/svc/action", json=req_body)
                assert resp.status_code in (502, 200)  # no upstream registered

            # 4th should be rate limited
            resp = await client.post("/proxy/svc/action", json=req_body)
            assert resp.status_code == 429

    @pytest.mark.asyncio
    async def test_proxy_invalid_signature(self, app, agent):
        req_body = {
            "agent_did": agent.did,
            "signature": "00" * 100,
            "algorithm": "ML-DSA-65",
            "fingerprint": "fake",
            "target_service": "svc",
            "body": "test",
        }
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post("/proxy/svc/action", json=req_body)
            assert resp.status_code == 401
