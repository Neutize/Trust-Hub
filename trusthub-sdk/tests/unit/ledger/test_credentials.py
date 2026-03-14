"""Tests for credential manager."""

import pytest
from datetime import datetime, timezone, timedelta

from trusthub.constants import CredentialStatus, MLDSALevel
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import CredentialExpiredError, CredentialRevokedError
from trusthub.ledger.credentials import CredentialManager
from trusthub.ledger.store import LedgerStore


@pytest.fixture
def cred_manager(tmp_path):
    store = LedgerStore(tmp_path / "ledger.db")
    signer = PQCSigner(MLDSALevel.LEVEL_2)
    keypair = signer.generate_keypair()
    return CredentialManager(store, signer, keypair)


class TestCredentialIssuance:
    def test_issue_credential(self, cred_manager):
        cred = cred_manager.issue(
            issuer_did="did:trusthub:acme:admin",
            subject_did="did:trusthub:acme:worker",
            credential_type="AgentCapability",
            claims={"capability": "tool:search"},
        )
        assert cred.credential_id
        assert cred.status == CredentialStatus.ACTIVE
        assert cred.claims["capability"] == "tool:search"

    def test_issue_with_ttl(self, cred_manager):
        cred = cred_manager.issue(
            issuer_did="a", subject_did="b",
            credential_type="Access", ttl_seconds=3600,
        )
        assert cred.expiration_date is not None
        assert cred.expiration_date > datetime.now(timezone.utc)

    def test_issue_without_ttl(self, cred_manager):
        cred = cred_manager.issue(
            issuer_did="a", subject_did="b",
            credential_type="Permanent",
        )
        assert cred.expiration_date is None

    def test_issue_records_in_ledger(self, cred_manager):
        cred_manager.issue("a", "b", "Test", {"key": "value"})
        creds = cred_manager.get_credentials("b")
        assert len(creds) == 1
        assert creds[0].claims["key"] == "value"


class TestCredentialVerification:
    def test_verify_valid_credential(self, cred_manager):
        cred = cred_manager.issue("a", "b", "Test")
        assert cred_manager.verify(cred.credential_id) is True

    def test_verify_nonexistent_returns_false(self, cred_manager):
        assert cred_manager.verify("nonexistent") is False

    def test_verify_revoked_raises(self, cred_manager):
        cred = cred_manager.issue("a", "b", "Test")
        cred_manager.revoke("a", cred.credential_id, "compromised")
        with pytest.raises(CredentialRevokedError):
            cred_manager.verify(cred.credential_id)

    def test_verify_expired_raises(self, tmp_path):
        import time
        from trusthub.crypto.signing import PQCSigner
        from trusthub.constants import MLDSALevel
        store = LedgerStore(tmp_path / "expired.db")
        signer = PQCSigner(MLDSALevel.LEVEL_2)
        keypair = signer.generate_keypair()
        mgr = CredentialManager(store, signer, keypair)
        cred = mgr.issue("a", "b", "Test", ttl_seconds=1)
        time.sleep(1.05)
        with pytest.raises(CredentialExpiredError):
            mgr.verify(cred.credential_id)


class TestCredentialRevocation:
    def test_revoke_credential(self, cred_manager):
        cred = cred_manager.issue("a", "b", "Test")
        rev = cred_manager.revoke("a", cred.credential_id, "compromised")
        assert rev.reason == "compromised"
        assert cred_manager.is_revoked(cred.credential_id)

    def test_not_revoked_by_default(self, cred_manager):
        cred = cred_manager.issue("a", "b", "Test")
        assert not cred_manager.is_revoked(cred.credential_id)


class TestGetCredentials:
    def test_get_by_subject(self, cred_manager):
        cred_manager.issue("a", "did:subject1", "Type1")
        cred_manager.issue("a", "did:subject1", "Type2")
        cred_manager.issue("a", "did:subject2", "Type1")
        creds = cred_manager.get_credentials("did:subject1")
        assert len(creds) == 2

    def test_get_empty(self, cred_manager):
        creds = cred_manager.get_credentials("did:nobody")
        assert len(creds) == 0
