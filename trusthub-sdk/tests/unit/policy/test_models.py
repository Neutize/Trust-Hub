"""Tests for policy data models."""

import pytest
from pydantic import ValidationError

from trusthub.constants import PolicyEffect
from trusthub.policy.models import (
    PolicyDecision,
    PolicyRule,
    PolicySet,
    Role,
    RoleBinding,
)


class TestRole:
    def test_create_role(self):
        role = Role(name="admin", capabilities=["*"])
        assert role.name == "admin"
        assert role.capabilities == ["*"]

    def test_role_default_capabilities(self):
        role = Role(name="reader")
        assert role.capabilities == []

    def test_role_is_frozen(self):
        role = Role(name="admin")
        with pytest.raises(ValidationError):
            role.name = "changed"


class TestPolicyRule:
    def test_create_rule(self):
        rule = PolicyRule(
            name="allow-all",
            subject="*",
            action="*",
            resource="*",
            effect=PolicyEffect.ALLOW,
            priority=100,
        )
        assert rule.name == "allow-all"
        assert rule.effect == PolicyEffect.ALLOW

    def test_rule_defaults(self):
        rule = PolicyRule(name="test", subject="did:trusthub:acme:abc")
        assert rule.action == "*"
        assert rule.resource == "*"
        assert rule.effect == PolicyEffect.ALLOW
        assert rule.priority == 100

    def test_deny_rule(self):
        rule = PolicyRule(
            name="deny-payment",
            subject="entity:agent",
            action="tool_call",
            resource="tool:payment_api",
            effect=PolicyEffect.DENY,
            priority=200,
        )
        assert rule.effect == PolicyEffect.DENY
        assert rule.priority == 200

    def test_audit_only_rule(self):
        rule = PolicyRule(
            name="audit-all",
            subject="*",
            effect=PolicyEffect.AUDIT_ONLY,
        )
        assert rule.effect == PolicyEffect.AUDIT_ONLY


class TestPolicySet:
    def test_create_empty_policy_set(self):
        ps = PolicySet()
        assert ps.version == "1.0"
        assert ps.default_effect == PolicyEffect.DENY
        assert ps.roles == {}
        assert ps.bindings == []
        assert ps.rules == []

    def test_create_full_policy_set(self):
        ps = PolicySet(
            version="1.0",
            default_effect=PolicyEffect.DENY,
            roles={
                "admin": Role(name="admin", capabilities=["*"]),
                "reader": Role(name="reader", capabilities=["service:read"]),
            },
            bindings=[
                RoleBinding(role="admin", subjects=["did:trusthub:acme:admin-*"]),
                RoleBinding(role="reader", subjects=["entity:agent"]),
            ],
            rules=[
                PolicyRule(name="allow-admin", subject="role:admin", effect=PolicyEffect.ALLOW, priority=200),
                PolicyRule(name="allow-read", subject="role:reader", action="read", effect=PolicyEffect.ALLOW),
            ],
        )
        assert len(ps.roles) == 2
        assert len(ps.bindings) == 2
        assert len(ps.rules) == 2

    def test_policy_set_serialization(self):
        ps = PolicySet(
            roles={"op": Role(name="op", capabilities=["tool:*"])},
            rules=[PolicyRule(name="r1", subject="*")],
        )
        data = ps.model_dump()
        ps2 = PolicySet(**data)
        assert ps2.roles["op"].capabilities == ["tool:*"]
        assert ps2.rules[0].name == "r1"


class TestPolicyDecision:
    def test_allow_decision(self):
        d = PolicyDecision(effect=PolicyEffect.ALLOW, reason="Matched rule 'allow-all'")
        assert d.effect == PolicyEffect.ALLOW
        assert d.matched_rule is None

    def test_deny_decision_with_rule(self):
        rule = PolicyRule(name="deny-test", subject="*", effect=PolicyEffect.DENY)
        d = PolicyDecision(effect=PolicyEffect.DENY, matched_rule=rule, reason="Matched")
        assert d.matched_rule.name == "deny-test"
