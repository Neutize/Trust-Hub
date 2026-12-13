"""A quarantined identity cannot get through the gateway's proxy."""

import pytest
from httpx import ASGITransport, AsyncClient

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import PolicyEffect
from trusthub.gateway.config import GatewayConfig
from trusthub.gateway.server import create_gateway
from trusthub.identity.resolver import DIDResolver
from trusthub.policy.models import PolicyRule, PolicySet


@pytest.fixture
def setup(tmp_path):
    resolver = DIDResolver()
    agent = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver,
                              audit_path=tmp_path / "agent-audit.db")
    config = GatewayConfig(**{
        name: tmp_path / f"{name}.db" for name in GatewayConfig.model_fields
        if name.endswith("_path") and name != "policy_path"
    })
    policy = PolicySet(default_effect=PolicyEffect.DENY, rules=[
        PolicyRule(name="mail-only", subject="*", resource="service:mail", effect=PolicyEffect.ALLOW)])
    return create_gateway(config, resolver=resolver, policy_set=policy), agent


async def call(app, agent, service="mail", signature=None):
    signed = agent.sign_message(b"hi")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        return (await client.post(f"/proxy/{service}/send", json={
            "agent_did": agent.did, "signature": signature or signed.signature.hex(),
            "algorithm": signed.algorithm, "fingerprint": signed.signer_fingerprint,
            "target_service": service, "body": "hi",
        })).status_code


async def test_quarantined_agent_is_refused_until_released(setup):
    app, agent = setup
    assert await call(app, agent) == 502  # allowed; there is no mail server in this test
    app.state.behavior_monitor.quarantine(agent.did, reason="test")
    assert await call(app, agent) == 403
    app.state.behavior_monitor.unquarantine(agent.did)
    assert await call(app, agent) == 502


async def test_repeated_refusals_raise_an_alert(setup):
    app, agent = setup
    for _ in range(5):
        assert await call(app, agent, service="payroll") == 403
    assert [a.threat_type.value for a in app.state.behavior_monitor.get_alerts()]


async def test_a_forged_signature_is_not_counted_against_the_agent(setup):
    app, agent = setup
    for _ in range(6):
        assert await call(app, agent, service="payroll", signature="00" * 3309) == 401
    assert not app.state.behavior_monitor.get_alerts()


async def test_a_deactivated_agent_is_refused(setup):
    app, agent = setup
    app.state.did_registry.store(agent.did_document)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.put(f"/console/identity/dids/{agent.did}/deactivate")
        assert r.status_code == 200
    assert await call(app, agent) == 401
