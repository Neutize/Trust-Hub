"""End-to-end tests for the Trust Hub Ledger."""

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import LedgerEntryType, MLDSALevel
from trusthub.crypto.signing import PQCSigner
from trusthub.identity.resolver import DIDResolver
from trusthub.ledger.credentials import CredentialManager
from trusthub.ledger.delegation import DelegationManager
from trusthub.ledger.integrity import (
    build_merkle_root,
    generate_inclusion_proof,
    verify_inclusion_proof,
    verify_ledger_chain,
)
from trusthub.ledger.scoring import TrustScorer
from trusthub.ledger.store import LedgerStore


class TestLedgerFullWorkflow:
    def _setup(self, tmp_path):
        resolver = DIDResolver()
        admin = TrustAgent.create(
            org="acme", entity_type="human",
            capabilities=["admin:*"], resolver=resolver,
            audit_path=tmp_path / "audit.db",
        )
        worker = TrustAgent.create(
            org="acme", entity_type="agent",
            capabilities=["tool:search"], resolver=resolver,
            audit_path=tmp_path / "audit.db",
        )
        store = LedgerStore(tmp_path / "ledger.db")
        signer = PQCSigner(MLDSALevel.LEVEL_3)
        keypair = signer.generate_keypair()
        cred_mgr = CredentialManager(store, signer, keypair)
        deleg_mgr = DelegationManager(store)
        scorer = TrustScorer(store)
        return admin, worker, store, cred_mgr, deleg_mgr, scorer

    def test_issue_credential_and_verify(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        cred = cred_mgr.issue(admin.did, worker.did, "AgentCapability", {"cap": "tool:search"})
        assert cred_mgr.verify(cred.credential_id) is True

    def test_delegate_and_verify(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        deleg_mgr.delegate(admin.did, worker.did, ["tool:search", "tool:calculator"])
        assert deleg_mgr.verify_delegation(worker.did, "tool:search") is True

    def test_revoke_credential(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        cred = cred_mgr.issue(admin.did, worker.did, "Access")
        cred_mgr.revoke(admin.did, cred.credential_id, "no longer needed")
        assert cred_mgr.is_revoked(cred.credential_id)

    def test_trust_proof_and_score(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        # Add trust proofs
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did,
                     {"proof_type": "identity_verified"})
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did,
                     {"proof_type": "handshake_completed"})
        # Issue credential
        cred_mgr.issue(admin.did, worker.did, "Verified")
        # Compute score
        score = scorer.compute_score(worker.did)
        assert score.score > 0.0
        assert score.components["verification"] > 0.0
        assert score.components["credential"] > 0.0

    def test_trust_score_decreases_after_revocation(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 2})
        score_before = scorer.compute_score(worker.did).score

        store.append(LedgerEntryType.REVOCATION, admin.did, worker.did, {"reason": "bad"})
        score_after = scorer.compute_score(worker.did).score
        assert score_after < score_before

    def test_merkle_proof_verification(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        e1 = store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        e2 = store.append(LedgerEntryType.CREDENTIAL, admin.did, worker.did, {"n": 2})
        e3 = store.append(LedgerEntryType.DELEGATION, admin.did, worker.did, {"n": 3})

        root = build_merkle_root(tmp_path / "ledger.db")
        assert root

        proof = generate_inclusion_proof(tmp_path / "ledger.db", e2.entry_id)
        assert verify_inclusion_proof(proof) is True
        assert proof.root_hash == root

    def test_ledger_chain_integrity(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        cred_mgr.issue(admin.did, worker.did, "Cap")
        deleg_mgr.delegate(admin.did, worker.did, ["tool:*"])
        scorer.record_score(worker.did)

        valid, count = verify_ledger_chain(tmp_path / "ledger.db")
        assert valid is True
        assert count >= 4

    def test_trust_agent_ledger_methods(self, tmp_path):
        resolver = DIDResolver()
        admin = TrustAgent.create(
            org="acme", entity_type="human", resolver=resolver,
            audit_path=tmp_path / "audit.db",
        )
        worker = TrustAgent.create(
            org="acme", entity_type="agent", resolver=resolver,
            audit_path=tmp_path / "audit.db",
        )
        admin.record_trust_proof(worker.did, "identity_verified")
        cred = admin.issue_credential(worker.did, "AgentCapability", {"cap": "tool:search"})
        assert cred.credential_id
        deleg = admin.delegate_capability(worker.did, ["tool:search"])
        assert deleg.delegation_id
        score = admin.get_trust_score(worker.did)
        assert score >= 0.0

    def test_multiple_credential_types(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        cred_mgr.issue(admin.did, worker.did, "AgentCapability", {"cap": "search"})
        cred_mgr.issue(admin.did, worker.did, "SecurityClearance", {"level": "high"})
        creds = cred_mgr.get_credentials(worker.did)
        assert len(creds) == 2
        types = {c.credential_type for c in creds}
        assert types == {"AgentCapability", "SecurityClearance"}

    def test_delegation_chain_depth(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        sub_worker = TrustAgent.create(
            org="acme", entity_type="agent", resolver=DIDResolver(),
            audit_path=tmp_path / "audit.db",
        )
        deleg_mgr.delegate(admin.did, worker.did, ["tool:*"], chain_depth=0)
        deleg_mgr.delegate(worker.did, sub_worker.did, ["tool:search"], chain_depth=1)
        assert deleg_mgr.check_chain_depth(sub_worker.did) == 1
        assert deleg_mgr.verify_delegation(sub_worker.did, "tool:search") is True

    def test_full_lifecycle_with_score_recording(self, tmp_path):
        admin, worker, store, cred_mgr, deleg_mgr, scorer = self._setup(tmp_path)
        # Trust proofs
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"type": "id_verified"})
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"type": "handshake"})
        # Credential
        cred = cred_mgr.issue(admin.did, worker.did, "Verified")
        # Delegation
        deleg_mgr.delegate(admin.did, worker.did, ["tool:*"])
        # Record score
        score_entry = scorer.record_score(worker.did)
        assert score_entry.score > 0.0
        # Verify chain
        valid, count = verify_ledger_chain(tmp_path / "ledger.db")
        assert valid is True
        assert count >= 5
