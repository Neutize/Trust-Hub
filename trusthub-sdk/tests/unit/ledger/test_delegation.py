"""Tests for delegation manager."""

import pytest

from trusthub.ledger.delegation import DelegationManager
from trusthub.ledger.store import LedgerStore


@pytest.fixture
def deleg_manager(tmp_path):
    store = LedgerStore(tmp_path / "ledger.db")
    return DelegationManager(store)


class TestDelegation:
    def test_delegate_capabilities(self, deleg_manager):
        d = deleg_manager.delegate(
            delegator_did="did:admin",
            delegate_did="did:worker",
            capabilities=["tool:search", "tool:calculator"],
        )
        assert d.delegation_id
        assert len(d.capabilities) == 2
        assert d.chain_depth == 0

    def test_delegate_with_ttl(self, deleg_manager):
        d = deleg_manager.delegate(
            "did:admin", "did:worker", ["tool:*"], ttl_seconds=3600,
        )
        assert d.expires_at is not None

    def test_delegate_with_constraints(self, deleg_manager):
        d = deleg_manager.delegate(
            "did:admin", "did:worker", ["tool:search"],
            constraints={"max_queries": 100},
        )
        assert d.constraints["max_queries"] == 100


class TestVerifyDelegation:
    def test_verify_active_delegation(self, deleg_manager):
        deleg_manager.delegate("did:admin", "did:worker", ["tool:search"])
        assert deleg_manager.verify_delegation("did:worker", "tool:search") is True

    def test_verify_wildcard_capability(self, deleg_manager):
        deleg_manager.delegate("did:admin", "did:worker", ["tool:*"])
        assert deleg_manager.verify_delegation("did:worker", "tool:search") is True

    def test_verify_no_delegation(self, deleg_manager):
        assert deleg_manager.verify_delegation("did:nobody", "tool:search") is False

    def test_verify_revoked_delegation(self, deleg_manager):
        d = deleg_manager.delegate("did:admin", "did:worker", ["tool:search"])
        deleg_manager.revoke_delegation("did:admin", d.delegation_id)
        assert deleg_manager.verify_delegation("did:worker", "tool:search") is False


class TestDelegationChain:
    def test_get_delegation_chain(self, deleg_manager):
        deleg_manager.delegate("did:admin", "did:worker", ["tool:search"])
        deleg_manager.delegate("did:admin", "did:worker", ["tool:calculator"])
        chain = deleg_manager.get_delegation_chain("did:worker")
        assert len(chain) == 2

    def test_chain_depth(self, deleg_manager):
        deleg_manager.delegate("did:admin", "did:worker", ["tool:*"], chain_depth=0)
        deleg_manager.delegate("did:worker", "did:sub", ["tool:search"], chain_depth=1)
        assert deleg_manager.check_chain_depth("did:sub") == 1

    def test_empty_chain(self, deleg_manager):
        chain = deleg_manager.get_delegation_chain("did:nobody")
        assert len(chain) == 0
        assert deleg_manager.check_chain_depth("did:nobody") == 0
