"""Tests for SQLite policy store."""

import pytest

from trusthub.constants import PolicyEffect
from trusthub.policy.models import PolicyRule, Role, RoleBinding
from trusthub.policy.store import PolicyStore


@pytest.fixture
def store(tmp_path):
    return PolicyStore(path=tmp_path / "test_policy.db")


class TestPolicyStoreRules:
    def test_add_and_list_rule(self, store):
        rule = PolicyRule(name="r1", subject="*", effect=PolicyEffect.ALLOW)
        store.add_rule(rule)
        rules = store.list_rules()
        assert len(rules) == 1
        assert rules[0].name == "r1"
        assert rules[0].effect == PolicyEffect.ALLOW

    def test_replace_rule(self, store):
        store.add_rule(PolicyRule(name="r1", subject="*", effect=PolicyEffect.ALLOW))
        store.add_rule(PolicyRule(name="r1", subject="*", effect=PolicyEffect.DENY))
        rules = store.list_rules()
        assert len(rules) == 1
        assert rules[0].effect == PolicyEffect.DENY

    def test_remove_rule(self, store):
        store.add_rule(PolicyRule(name="r1", subject="*"))
        assert store.remove_rule("r1") is True
        assert store.remove_rule("r1") is False
        assert store.list_rules() == []

    def test_multiple_rules(self, store):
        store.add_rule(PolicyRule(name="r1", subject="did:a", priority=100))
        store.add_rule(PolicyRule(name="r2", subject="did:b", priority=200))
        rules = store.list_rules()
        assert len(rules) == 2


class TestPolicyStoreRoles:
    def test_add_and_list_role(self, store):
        store.add_role(Role(name="admin", capabilities=["*"]))
        roles = store.list_roles()
        assert "admin" in roles
        assert roles["admin"].capabilities == ["*"]

    def test_remove_role(self, store):
        store.add_role(Role(name="admin", capabilities=["*"]))
        assert store.remove_role("admin") is True
        assert store.list_roles() == {}


class TestPolicyStoreBindings:
    def test_add_and_list_binding(self, store):
        store.add_binding("admin", "did:trusthub:acme:admin-*")
        bindings = store.list_bindings()
        assert len(bindings) == 1
        assert bindings[0].role == "admin"
        assert "did:trusthub:acme:admin-*" in bindings[0].subjects

    def test_remove_binding(self, store):
        store.add_binding("admin", "did:trusthub:acme:admin-*")
        assert store.remove_binding("admin", "did:trusthub:acme:admin-*") is True
        assert store.list_bindings() == []

    def test_duplicate_binding_ignored(self, store):
        store.add_binding("admin", "did:a")
        store.add_binding("admin", "did:a")
        bindings = store.list_bindings()
        assert len(bindings[0].subjects) == 1


class TestPolicyStoreConfig:
    def test_default_effect(self, store):
        assert store.get_default_effect() == PolicyEffect.DENY

    def test_set_default_effect(self, store):
        store.set_default_effect(PolicyEffect.ALLOW)
        assert store.get_default_effect() == PolicyEffect.ALLOW


class TestPolicyStoreExport:
    def test_to_policy_set(self, store):
        store.add_rule(PolicyRule(name="r1", subject="*", effect=PolicyEffect.ALLOW))
        store.add_role(Role(name="admin", capabilities=["*"]))
        store.add_binding("admin", "did:trusthub:acme:*")
        store.set_default_effect(PolicyEffect.DENY)

        ps = store.to_policy_set()
        assert ps.default_effect == PolicyEffect.DENY
        assert len(ps.rules) == 1
        assert "admin" in ps.roles
        assert len(ps.bindings) == 1

    def test_export_empty_store(self, store):
        ps = store.to_policy_set()
        assert ps.rules == []
        assert ps.roles == {}
        assert ps.bindings == []
