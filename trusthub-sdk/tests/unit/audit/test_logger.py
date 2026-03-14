"""Tests for audit logging."""

import pytest

from trusthub.audit.integrity import verify_audit_chain
from trusthub.audit.logger import AuditLogger
from trusthub.exceptions import ChainIntegrityError


@pytest.fixture
def audit(tmp_path):
    return AuditLogger(path=tmp_path / "test_audit.db")


class TestAuditLogger:
    def test_log_entry(self, audit):
        entry = audit.log(
            agent_did="did:trusthub:acme:abc",
            action="test_action",
        )
        assert entry.agent_did == "did:trusthub:acme:abc"
        assert entry.action == "test_action"
        assert entry.result == "success"

    def test_chain_linking(self, audit):
        e1 = audit.log(agent_did="did:trusthub:acme:abc", action="action1")
        e2 = audit.log(agent_did="did:trusthub:acme:abc", action="action2")
        assert e2.previous_hash == e1.entry_hash

    def test_query_by_agent(self, audit):
        audit.log(agent_did="did:trusthub:acme:abc", action="a1")
        audit.log(agent_did="did:trusthub:acme:xyz", action="a2")
        audit.log(agent_did="did:trusthub:acme:abc", action="a3")
        results = audit.query(agent_did="did:trusthub:acme:abc")
        assert len(results) == 2

    def test_query_by_action(self, audit):
        audit.log(agent_did="did:trusthub:acme:abc", action="sign")
        audit.log(agent_did="did:trusthub:acme:abc", action="verify")
        results = audit.query(action="sign")
        assert len(results) == 1

    def test_count(self, audit):
        audit.log(agent_did="did:trusthub:acme:abc", action="a1")
        audit.log(agent_did="did:trusthub:acme:abc", action="a2")
        assert audit.count() == 2

    def test_log_with_metadata(self, audit):
        entry = audit.log(
            agent_did="did:trusthub:acme:abc",
            action="tool_call",
            metadata={"tool": "payment_api", "amount": 500},
        )
        assert entry.metadata["tool"] == "payment_api"


class TestAuditIntegrity:
    def test_valid_chain(self, tmp_path):
        audit = AuditLogger(path=tmp_path / "audit.db")
        for i in range(10):
            audit.log(agent_did="did:trusthub:acme:abc", action=f"action_{i}")
        valid, count = verify_audit_chain(path=tmp_path / "audit.db")
        assert valid is True
        assert count == 10

    def test_empty_chain(self, tmp_path):
        AuditLogger(path=tmp_path / "audit.db")
        valid, count = verify_audit_chain(path=tmp_path / "audit.db")
        assert valid is True
        assert count == 0

    def test_tampered_chain_detected(self, tmp_path):
        import sqlite3

        db_path = tmp_path / "audit.db"
        audit = AuditLogger(path=db_path)
        audit.log(agent_did="did:trusthub:acme:abc", action="action_1")
        audit.log(agent_did="did:trusthub:acme:abc", action="action_2")
        audit.log(agent_did="did:trusthub:acme:abc", action="action_3")

        # Tamper with entry 2
        conn = sqlite3.connect(str(db_path))
        conn.execute("UPDATE audit_log SET action = 'TAMPERED' WHERE sequence = 2")
        conn.commit()
        conn.close()

        with pytest.raises(ChainIntegrityError):
            verify_audit_chain(path=db_path)
