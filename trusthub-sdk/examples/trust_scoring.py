"""Trust Scoring Example — demonstrates the trust scoring pipeline.

Creates agents, issues credentials, delegates capabilities, and computes
trust scores based on ledger history.
"""

from pathlib import Path
from tempfile import mkdtemp

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import LedgerEntryType, MLDSALevel
from trusthub.crypto.signing import PQCSigner
from trusthub.identity.resolver import DIDResolver
from trusthub.ledger.credentials import CredentialManager
from trusthub.ledger.delegation import DelegationManager
from trusthub.ledger.scoring import TrustScorer
from trusthub.ledger.store import LedgerStore


def main():
    tmp = Path(mkdtemp())
    resolver = DIDResolver()

    # Create agents
    admin = TrustAgent.create(
        org="acme", entity_type="human",
        capabilities=["admin:*"], resolver=resolver,
        audit_path=tmp / "audit.db",
    )
    worker = TrustAgent.create(
        org="acme", entity_type="agent",
        capabilities=["tool:search"], resolver=resolver,
        audit_path=tmp / "audit.db",
    )

    print(f"Admin DID:  {admin.did}")
    print(f"Worker DID: {worker.did}")

    # Initialize ledger subsystems
    store = LedgerStore(tmp / "ledger.db")
    signer = PQCSigner(MLDSALevel.LEVEL_3)
    keypair = signer.generate_keypair()
    cred_mgr = CredentialManager(store, signer, keypair)
    deleg_mgr = DelegationManager(store)
    scorer = TrustScorer(store)

    # 1. Record trust proofs
    store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did,
                 {"proof_type": "identity_verified"})
    store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did,
                 {"proof_type": "handshake_completed"})
    print("\n[+] Recorded 2 trust proofs")

    # 2. Issue credential
    cred = cred_mgr.issue(admin.did, worker.did, "AgentCapability",
                          {"capability": "tool:search"})
    print(f"[+] Issued credential: {cred.credential_id}")

    # 3. Delegate capabilities
    deleg_mgr.delegate(admin.did, worker.did, ["tool:search", "tool:calculator"])
    print("[+] Delegated capabilities: tool:search, tool:calculator")

    # 4. Compute trust score
    score = scorer.compute_score(worker.did)
    print(f"\n--- Trust Score for {worker.did[:40]}... ---")
    print(f"  Overall Score: {score.score:.4f}")
    for component, value in score.components.items():
        print(f"  {component}: {value:.4f}")

    # 5. Record and retrieve
    scorer.record_score(worker.did)
    latest = scorer.get_latest_score(worker.did)
    print(f"\n[+] Score persisted to ledger: {latest.score:.4f}")

    print("\nDone!")


if __name__ == "__main__":
    main()
