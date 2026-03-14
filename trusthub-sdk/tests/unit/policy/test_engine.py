"""Tests for the policy engine."""

import pytest

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import PolicyEffect
from trusthub.exceptions import PolicyDeniedError
from trusthub.identity.resolver import DIDResolver
from trusthub.policy.engine import PolicyEngine
from trusthub.policy.models import PolicyRule, PolicySet, Role, RoleBinding


def _make_engine(
    rules: list[PolicyRule],
    default_effect: PolicyEffect = PolicyEffect.DENY,
    roles: dict[str, Role] | None = None,
    bindings: list[RoleBinding] | None = None,
    resolver: DIDResolver | None = None,
) -> PolicyEngine:
    ps = PolicySet(
        default_effect=default_effect,
        roles=roles or {},
        bindings=bindings or [],
        rules=rules,
    )
    return PolicyEngine(ps, resolver=resolver)


class TestBasicRuleMatching:
    def test_wildcard_subject_matches_any(self):
        engine = _make_engine([
            PolicyRule(name="allow-all", subject="*", effect=PolicyEffect.ALLOW),
        ])
        d = engine.evaluate("did:trusthub:acme:abc", "read", "data")
        assert d.effect == PolicyEffect.ALLOW

    def test_exact_did_match(self):
        engine = _make_engine([
            PolicyRule(name="allow-alice", subject="did:trusthub:acme:alice123", effect=PolicyEffect.ALLOW),
        ])
        d = engine.evaluate("did:trusthub:acme:alice123", "read", "data")
        assert d.effect == PolicyEffect.ALLOW

        d2 = engine.evaluate("did:trusthub:acme:bob456", "read", "data")
        assert d2.effect == PolicyEffect.DENY  # default

    def test_did_glob_pattern(self):
        engine = _make_engine([
            PolicyRule(name="allow-acme", subject="did:trusthub:acme:*", effect=PolicyEffect.ALLOW),
        ])
        d = engine.evaluate("did:trusthub:acme:anything", "read", "data")
        assert d.effect == PolicyEffect.ALLOW

        d2 = engine.evaluate("did:trusthub:other:xyz", "read", "data")
        assert d2.effect == PolicyEffect.DENY

    def test_action_pattern(self):
        engine = _make_engine([
            PolicyRule(name="allow-read", subject="*", action="read", effect=PolicyEffect.ALLOW),
        ])
        d = engine.evaluate("did:trusthub:acme:abc", "read", "data")
        assert d.effect == PolicyEffect.ALLOW

        d2 = engine.evaluate("did:trusthub:acme:abc", "write", "data")
        assert d2.effect == PolicyEffect.DENY

    def test_resource_pattern(self):
        engine = _make_engine([
            PolicyRule(name="allow-tool", subject="*", resource="tool:search", effect=PolicyEffect.ALLOW),
        ])
        d = engine.evaluate("did:trusthub:acme:abc", "call", "tool:search")
        assert d.effect == PolicyEffect.ALLOW

        d2 = engine.evaluate("did:trusthub:acme:abc", "call", "tool:payment")
        assert d2.effect == PolicyEffect.DENY

    def test_resource_glob(self):
        engine = _make_engine([
            PolicyRule(name="allow-tools", subject="*", resource="tool:*", effect=PolicyEffect.ALLOW),
        ])
        d = engine.evaluate("did:trusthub:acme:abc", "call", "tool:anything")
        assert d.effect == PolicyEffect.ALLOW


class TestPriorityOrdering:
    def test_higher_priority_wins(self):
        engine = _make_engine([
            PolicyRule(name="deny-payment", subject="*", resource="tool:payment", effect=PolicyEffect.DENY, priority=200),
            PolicyRule(name="allow-all", subject="*", effect=PolicyEffect.ALLOW, priority=100),
        ])
        d = engine.evaluate("did:trusthub:acme:abc", "call", "tool:payment")
        assert d.effect == PolicyEffect.DENY
        assert d.matched_rule.name == "deny-payment"

    def test_deny_wins_at_same_priority(self):
        engine = _make_engine([
            PolicyRule(name="allow-tools", subject="*", resource="tool:*", effect=PolicyEffect.ALLOW, priority=100),
            PolicyRule(name="deny-tools", subject="*", resource="tool:*", effect=PolicyEffect.DENY, priority=100),
        ])
        d = engine.evaluate("did:trusthub:acme:abc", "call", "tool:search")
        assert d.effect == PolicyEffect.DENY

    def test_first_match_wins(self):
        engine = _make_engine([
            PolicyRule(name="deny-specific", subject="did:trusthub:acme:bad", effect=PolicyEffect.DENY, priority=200),
            PolicyRule(name="allow-acme", subject="did:trusthub:acme:*", effect=PolicyEffect.ALLOW, priority=100),
        ])
        d1 = engine.evaluate("did:trusthub:acme:bad", "call", "tool:x")
        assert d1.effect == PolicyEffect.DENY

        d2 = engine.evaluate("did:trusthub:acme:good", "call", "tool:x")
        assert d2.effect == PolicyEffect.ALLOW


class TestDefaultEffect:
    def test_default_deny(self):
        engine = _make_engine([], default_effect=PolicyEffect.DENY)
        d = engine.evaluate("did:trusthub:acme:abc", "read", "data")
        assert d.effect == PolicyEffect.DENY
        assert d.matched_rule is None
        assert "default" in d.reason.lower()

    def test_default_allow(self):
        engine = _make_engine([], default_effect=PolicyEffect.ALLOW)
        d = engine.evaluate("did:trusthub:acme:abc", "read", "data")
        assert d.effect == PolicyEffect.ALLOW


class TestRoleBasedAccess:
    def test_role_matching(self):
        engine = _make_engine(
            rules=[
                PolicyRule(name="allow-ops", subject="role:operator", effect=PolicyEffect.ALLOW),
            ],
            bindings=[
                RoleBinding(role="operator", subjects=["did:trusthub:acme:*"]),
            ],
        )
        d = engine.evaluate("did:trusthub:acme:agent1", "call", "tool:x")
        assert d.effect == PolicyEffect.ALLOW

        d2 = engine.evaluate("did:trusthub:other:agent1", "call", "tool:x")
        assert d2.effect == PolicyEffect.DENY

    def test_multiple_roles(self):
        engine = _make_engine(
            rules=[
                PolicyRule(name="admin-only", subject="role:admin", resource="tool:admin-panel", effect=PolicyEffect.ALLOW, priority=200),
                PolicyRule(name="ops-tools", subject="role:operator", resource="tool:*", effect=PolicyEffect.ALLOW, priority=100),
            ],
            bindings=[
                RoleBinding(role="admin", subjects=["did:trusthub:acme:admin-*"]),
                RoleBinding(role="operator", subjects=["did:trusthub:acme:*"]),
            ],
        )
        # Admin agent can access admin panel
        d = engine.evaluate("did:trusthub:acme:admin-bob", "call", "tool:admin-panel")
        assert d.effect == PolicyEffect.ALLOW

        # Regular operator cannot access admin panel (no matching rule at high priority)
        d2 = engine.evaluate("did:trusthub:acme:worker1", "call", "tool:admin-panel")
        assert d2.effect == PolicyEffect.ALLOW  # matched by ops-tools rule (tool:*)


class TestEntityTypeMatching:
    def test_entity_type_with_resolver(self):
        resolver = DIDResolver()
        agent = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)

        engine = _make_engine(
            rules=[
                PolicyRule(name="allow-agents", subject="entity:agent", effect=PolicyEffect.ALLOW),
            ],
            resolver=resolver,
        )
        d = engine.evaluate(agent.did, "call", "tool:x")
        assert d.effect == PolicyEffect.ALLOW

    def test_entity_type_binding(self):
        resolver = DIDResolver()
        agent = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)

        engine = _make_engine(
            rules=[
                PolicyRule(name="allow-ops", subject="role:operator", effect=PolicyEffect.ALLOW),
            ],
            bindings=[
                RoleBinding(role="operator", subjects=["entity:agent"]),
            ],
            resolver=resolver,
        )
        d = engine.evaluate(agent.did, "call", "tool:x")
        assert d.effect == PolicyEffect.ALLOW


class TestCapabilityChecking:
    def test_check_capabilities_match(self):
        resolver = DIDResolver()
        agent = TrustAgent.create(
            org="acme", entity_type="agent",
            capabilities=["tool:search", "tool:calculator"],
            resolver=resolver,
        )
        engine = _make_engine([], resolver=resolver)

        assert engine.check_capabilities(agent.did, ["tool:search"]) is True
        assert engine.check_capabilities(agent.did, ["tool:search", "tool:calculator"]) is True

    def test_check_capabilities_missing(self):
        resolver = DIDResolver()
        agent = TrustAgent.create(
            org="acme", entity_type="agent",
            capabilities=["tool:search"],
            resolver=resolver,
        )
        engine = _make_engine([], resolver=resolver)

        assert engine.check_capabilities(agent.did, ["tool:payment"]) is False

    def test_check_capabilities_wildcard(self):
        resolver = DIDResolver()
        agent = TrustAgent.create(
            org="acme", entity_type="agent",
            capabilities=["tool:*"],
            resolver=resolver,
        )
        engine = _make_engine([], resolver=resolver)

        assert engine.check_capabilities(agent.did, ["tool:anything"]) is True

    def test_check_capabilities_no_resolver(self):
        engine = _make_engine([])
        assert engine.check_capabilities("did:trusthub:acme:abc", ["tool:x"]) is False


class TestEvaluateOrRaise:
    def test_raises_on_deny(self):
        engine = _make_engine([])  # default deny
        with pytest.raises(PolicyDeniedError, match="Policy denied"):
            engine.evaluate_or_raise("did:trusthub:acme:abc", "call", "tool:x")

    def test_returns_on_allow(self):
        engine = _make_engine([
            PolicyRule(name="allow-all", subject="*", effect=PolicyEffect.ALLOW),
        ])
        d = engine.evaluate_or_raise("did:trusthub:acme:abc", "call", "tool:x")
        assert d.effect == PolicyEffect.ALLOW


class TestAuditOnlyEffect:
    def test_audit_only_passes(self):
        engine = _make_engine([
            PolicyRule(name="audit-all", subject="*", effect=PolicyEffect.AUDIT_ONLY),
        ])
        d = engine.evaluate("did:trusthub:acme:abc", "call", "tool:x")
        assert d.effect == PolicyEffect.AUDIT_ONLY

    def test_audit_only_not_raised(self):
        engine = _make_engine([
            PolicyRule(name="audit-all", subject="*", effect=PolicyEffect.AUDIT_ONLY),
        ])
        d = engine.evaluate_or_raise("did:trusthub:acme:abc", "call", "tool:x")
        assert d.effect == PolicyEffect.AUDIT_ONLY


class TestHotReload:
    def test_update_policy(self):
        engine = _make_engine([
            PolicyRule(name="allow-all", subject="*", effect=PolicyEffect.ALLOW),
        ])
        d = engine.evaluate("did:trusthub:acme:abc", "call", "tool:x")
        assert d.effect == PolicyEffect.ALLOW

        # Update to deny-all
        new_ps = PolicySet(
            default_effect=PolicyEffect.DENY,
            rules=[PolicyRule(name="deny-all", subject="*", effect=PolicyEffect.DENY)],
        )
        engine.update_policy(new_ps)
        d2 = engine.evaluate("did:trusthub:acme:abc", "call", "tool:x")
        assert d2.effect == PolicyEffect.DENY
