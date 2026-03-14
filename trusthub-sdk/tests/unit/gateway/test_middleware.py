"""Tests for gateway middleware components."""

import pytest

from trusthub.agent.trust_agent import TrustAgent
from trusthub.audit.logger import AuditLogger
from trusthub.constants import PolicyEffect
from trusthub.exceptions import (
    DIDNotFoundError,
    PolicyDeniedError,
    RateLimitExceededError,
    VerificationError,
)
from trusthub.gateway.middleware import (
    AuditMiddleware,
    IdentityVerifier,
    PolicyEnforcer,
    RateLimiter,
)
from trusthub.identity.resolver import DIDResolver
from trusthub.policy.engine import PolicyEngine
from trusthub.policy.models import PolicyRule, PolicySet


class TestIdentityVerifier:
    def _setup(self):
        resolver = DIDResolver()
        agent = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)
        verifier = IdentityVerifier(resolver)
        return agent, verifier

    def test_valid_signature(self):
        agent, verifier = self._setup()
        payload = b"test payload"
        signed = agent.sign_message(payload)
        assert verifier.verify(
            agent.did,
            signed.signature.hex(),
            signed.algorithm,
            payload,
        )

    def test_invalid_signature(self):
        agent, verifier = self._setup()
        with pytest.raises(VerificationError):
            verifier.verify(agent.did, "00" * 100, "ML-DSA-65", b"test")

    def test_unknown_did(self):
        resolver = DIDResolver()
        verifier = IdentityVerifier(resolver)
        with pytest.raises(DIDNotFoundError, match="Cannot resolve"):
            verifier.verify("did:trusthub:acme:unknown", "00", "ML-DSA-65", b"test")

    def test_different_security_levels(self):
        for level in [2, 3, 5]:
            resolver = DIDResolver()
            agent = TrustAgent.create(
                org="acme", entity_type="agent",
                security_level=level, resolver=resolver,
            )
            verifier = IdentityVerifier(resolver)
            payload = b"test"
            signed = agent.sign_message(payload)
            assert verifier.verify(
                agent.did, signed.signature.hex(), signed.algorithm, payload,
            )


class TestPolicyEnforcer:
    def _make_enforcer(self, rules, default=PolicyEffect.DENY, audit=None):
        ps = PolicySet(default_effect=default, rules=rules)
        engine = PolicyEngine(ps)
        return PolicyEnforcer(engine, audit=audit)

    def test_allow(self):
        enforcer = self._make_enforcer([
            PolicyRule(name="allow-all", subject="*", effect=PolicyEffect.ALLOW),
        ])
        result = enforcer.enforce("did:trusthub:acme:abc", "call", "tool:x")
        assert result == PolicyEffect.ALLOW

    def test_deny_raises(self):
        enforcer = self._make_enforcer([])  # default deny
        with pytest.raises(PolicyDeniedError, match="Access denied"):
            enforcer.enforce("did:trusthub:acme:abc", "call", "tool:x")

    def test_audit_only(self):
        enforcer = self._make_enforcer([
            PolicyRule(name="audit-all", subject="*", effect=PolicyEffect.AUDIT_ONLY),
        ])
        result = enforcer.enforce("did:trusthub:acme:abc", "call", "tool:x")
        assert result == PolicyEffect.AUDIT_ONLY

    def test_deny_logged_to_audit(self):
        audit = AuditLogger()
        enforcer = self._make_enforcer([], audit=audit)
        with pytest.raises(PolicyDeniedError):
            enforcer.enforce("did:trusthub:acme:abc", "call", "tool:x")

        entries = audit.query(agent_did="did:trusthub:acme:abc", limit=10)
        assert any("policy:denied" in e.action for e in entries)


class TestRateLimiter:
    def test_within_limit(self):
        limiter = RateLimiter(requests_per_minute=10)
        for _ in range(10):
            assert limiter.check("did:trusthub:acme:abc") is True

    def test_exceeds_limit(self):
        limiter = RateLimiter(requests_per_minute=5)
        for _ in range(5):
            limiter.check("did:trusthub:acme:abc")
        with pytest.raises(RateLimitExceededError, match="Rate limit exceeded"):
            limiter.check("did:trusthub:acme:abc")

    def test_per_did_isolation(self):
        limiter = RateLimiter(requests_per_minute=3)
        for _ in range(3):
            limiter.check("did:a")
        # did:a is at limit, but did:b should be fine
        assert limiter.check("did:b") is True

    def test_reset_specific_did(self):
        limiter = RateLimiter(requests_per_minute=3)
        for _ in range(3):
            limiter.check("did:a")
        limiter.reset("did:a")
        assert limiter.check("did:a") is True

    def test_reset_all(self):
        limiter = RateLimiter(requests_per_minute=3)
        for _ in range(3):
            limiter.check("did:a")
        for _ in range(3):
            limiter.check("did:b")
        limiter.reset()
        assert limiter.check("did:a") is True
        assert limiter.check("did:b") is True


class TestAuditMiddleware:
    def test_log_request(self):
        audit = AuditLogger()
        mw = AuditMiddleware(audit)
        req_id = mw.log_request("did:trusthub:acme:abc", "tool_call", "tool:search")
        assert req_id is not None

        entries = audit.query(agent_did="did:trusthub:acme:abc", limit=10)
        assert any("gateway:request" in e.action for e in entries)

    def test_log_response(self):
        audit = AuditLogger()
        mw = AuditMiddleware(audit)
        mw.log_response(
            "did:trusthub:acme:abc", "tool_call", "success", "req-123",
            status_code=200, duration_ms=42.5,
        )
        entries = audit.query(agent_did="did:trusthub:acme:abc", limit=10)
        assert any("gateway:response" in e.action for e in entries)

    def test_request_response_pair(self):
        audit = AuditLogger()
        mw = AuditMiddleware(audit)
        req_id = mw.log_request("did:a", "call", "tool:x")
        mw.log_response("did:a", "call", "success", req_id)
        entries = audit.query(agent_did="did:a", limit=10)
        assert len(entries) >= 2
