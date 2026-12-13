"""Full lifecycle integration tests — all 5 products working together.

Identity -> Gateway -> Ledger -> Console -> Credentials across 2 organizations.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import LedgerEntryType, MLDSALevel, PolicyEffect
from trusthub.credentials.issuer import CredentialIssuer
from trusthub.credentials.verifier import CredentialVerifier
from trusthub.credentials.holder import CredentialHolder
from trusthub.crypto.signing import PQCSigner
from trusthub.federation.resolver import FederatedResolver
from trusthub.gateway.config import GatewayConfig
from trusthub.gateway.server import create_gateway
from trusthub.identity.resolver import DIDResolver
from trusthub.ledger.credentials import CredentialManager
from trusthub.ledger.delegation import DelegationManager
from trusthub.ledger.integrity import verify_ledger_chain, build_merkle_root
from trusthub.ledger.scoring import TrustScorer
from trusthub.ledger.store import LedgerStore
from trusthub.policy.models import PolicyRule, PolicySet


@pytest.fixture
def setup(tmp_path):
    resolver = DIDResolver()
    policy_set = PolicySet(
        default_effect=PolicyEffect.ALLOW,
        rules=[PolicyRule(name="default-allow", subject="*", effect=PolicyEffect.ALLOW)],
    )
    config = GatewayConfig(
        audit_path=tmp_path / "audit.db",
        registry_path=tmp_path / "registry.db",
        ledger_path=tmp_path / "ledger.db",
        policy_db_path=tmp_path / "policy.db",
    )
    app = create_gateway(config=config, resolver=resolver, policy_set=policy_set)
    return app, resolver, tmp_path


@pytest.fixture
async def client(setup):
    app, resolver, tmp_path = setup
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c, resolver, tmp_path


class TestFullLifecycle:
    @pytest.mark.asyncio
    async def test_identity_through_all_products(self, client):
        c, resolver, tmp_path = client

        # 1. Create identity via Console API
        resp = await c.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
            "capabilities": ["tool:search"],
        })
        assert resp.status_code == 200
        did = resp.json()["did"]

        # 2. Verify identity exists in Console
        resp = await c.get(f"/console/identity/dids/{did}")
        assert resp.status_code == 200
        assert resp.json()["id"] == did

        # 3. Add policy rule via Console
        resp = await c.post("/console/policy/rules", json={
            "name": "allow-acme", "subject": "did:trusthub:acme:*",
            "effect": "allow", "priority": 100,
        })
        assert resp.status_code == 200

        # 4. Test policy via Console
        resp = await c.post("/console/policy/test", json={
            "agent_did": did, "action": "tool_call",
            "resource": "service:search",
        })
        assert resp.json()["effect"] == "allow"

        # 5. Verify audit trail
        resp = await c.get("/console/audit/entries")
        assert resp.json()["count"] >= 1

        # 6. Check org stats
        resp = await c.get("/console/org/acme/stats")
        assert resp.json()["total_dids"] >= 1

    @pytest.mark.asyncio
    async def test_ledger_credential_flow(self, client):
        c, resolver, tmp_path = client

        # Create issuer and subject via Console
        resp1 = await c.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "human",
        })
        issuer_did = resp1.json()["did"]

        resp2 = await c.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
        })
        subject_did = resp2.json()["did"]

        # Use ledger store directly for credential operations
        store = LedgerStore(tmp_path / "cred_ledger.db")
        signer = PQCSigner(MLDSALevel.LEVEL_3)
        keypair = signer.generate_keypair()
        cred_mgr = CredentialManager(store, signer, keypair)

        # Issue and verify
        cred = cred_mgr.issue(issuer_did, subject_did, "AgentCapability",
                              {"cap": "tool:search"})
        assert cred_mgr.verify(cred.credential_id)

        # Score
        scorer = TrustScorer(store)
        score = scorer.compute_score(subject_did)
        assert score.score > 0

    @pytest.mark.asyncio
    async def test_w3c_credential_exchange(self, client):
        c, resolver, tmp_path = client

        # Create agents
        issuer_agent = TrustAgent.create(
            org="acme", entity_type="human", resolver=resolver,
            audit_path=tmp_path / "audit2.db",
        )
        holder_agent = TrustAgent.create(
            org="acme", entity_type="agent", resolver=resolver,
            audit_path=tmp_path / "audit2.db",
        )

        # Use issuer's own keypair so verifier can match the DID document's public key
        signer = PQCSigner(MLDSALevel.LEVEL_3)
        keypair = issuer_agent._signing_keypair

        # Issue W3C credential
        ci = CredentialIssuer(signer=signer, keypair=keypair)
        w3c_cred = ci.issue(
            issuer_did=issuer_agent.did,
            subject_did=holder_agent.did,
            credential_types=["VerifiableCredential", "AgentCapability"],
            claims={"capability": "tool:search"},
        )
        assert w3c_cred.proof is not None

        # Holder stores and presents
        holder = CredentialHolder(holder_did=holder_agent.did)
        holder.store(w3c_cred)
        presentation = holder.create_presentation(
            credential_ids=[w3c_cred.id],
            signer=signer, keypair=holder_agent._signing_keypair,
        )
        assert len(presentation.verifiable_credential) == 1

        # Verifier checks
        verifier = CredentialVerifier(resolver=resolver, signer=signer)
        assert verifier.verify(w3c_cred) is True
        result = verifier.verify_presentation(presentation)
        assert result["valid"] is True

    @pytest.mark.asyncio
    async def test_cross_org_federation(self, client):
        c, resolver_a, tmp_path = client

        resolver_b = DIDResolver()
        agent_a = TrustAgent.create(
            org="acme", entity_type="agent", resolver=resolver_a,
            audit_path=tmp_path / "fed_a.db",
        )
        agent_b = TrustAgent.create(
            org="globex", entity_type="agent", resolver=resolver_b,
            audit_path=tmp_path / "fed_b.db",
        )

        # Federate
        federated = FederatedResolver(resolver_a, "acme")
        federated.add_remote_resolver("globex", resolver_b)

        # Resolve cross-org
        doc = federated.resolve(agent_b.did)
        assert doc.id == agent_b.did

        # Record trust
        record = federated.record_cross_org_trust(
            agent_a.did, agent_b.did, trust_score=0.8,
        )
        assert record.source_org == "acme"
        assert record.target_org == "globex"

        # Compute cross-org trust
        score = federated.compute_cross_org_trust("globex")
        assert score > 0

    @pytest.mark.asyncio
    async def test_ledger_integrity_after_operations(self, client):
        c, resolver, tmp_path = client

        store = LedgerStore(tmp_path / "integrity_ledger.db")
        signer = PQCSigner(MLDSALevel.LEVEL_3)
        keypair = signer.generate_keypair()

        admin = TrustAgent.create(
            org="acme", entity_type="human", resolver=resolver,
            audit_path=tmp_path / "int_audit.db",
        )
        worker = TrustAgent.create(
            org="acme", entity_type="agent", resolver=resolver,
            audit_path=tmp_path / "int_audit.db",
        )

        # Multiple operations
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"n": 1})
        cred_mgr = CredentialManager(store, signer, keypair)
        cred_mgr.issue(admin.did, worker.did, "Cap")
        deleg_mgr = DelegationManager(store)
        deleg_mgr.delegate(admin.did, worker.did, ["tool:*"])
        scorer = TrustScorer(store)
        scorer.record_score(worker.did)

        # Verify chain integrity
        valid, count = verify_ledger_chain(tmp_path / "integrity_ledger.db")
        assert valid is True
        assert count >= 4

        # Verify Merkle root
        root = build_merkle_root(tmp_path / "integrity_ledger.db")
        assert root is not None

    @pytest.mark.asyncio
    async def test_gateway_health_and_console(self, client):
        c, resolver, tmp_path = client

        # Health check
        resp = await c.get("/health")
        assert resp.status_code == 200

        # Console identity stats
        resp = await c.get("/console/identity/stats")
        assert resp.status_code == 200

        # Console audit verify
        resp = await c.get("/console/audit/verify")
        assert resp.status_code == 200
        assert resp.json()["valid"] is True

    @pytest.mark.asyncio
    async def test_two_orgs_full_workflow(self, client):
        c, resolver, tmp_path = client

        # Create agents for two orgs
        resp1 = await c.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "human",
        })
        resp2 = await c.post("/console/identity/dids", json={
            "org": "globex", "entity_type": "agent",
        })

        acme_did = resp1.json()["did"]
        globex_did = resp2.json()["did"]

        # Both orgs visible
        resp = await c.get("/console/org")
        orgs = {o["org_id"] for o in resp.json()["organizations"]}
        # Gateway creates its own org too, so check our orgs are present
        assert "acme" in orgs
        assert "globex" in orgs

        # Policy allows both
        resp = await c.post("/console/policy/test", json={
            "agent_did": acme_did, "action": "tool_call", "resource": "*",
        })
        assert resp.json()["effect"] == "allow"

        resp = await c.post("/console/policy/test", json={
            "agent_did": globex_did, "action": "tool_call", "resource": "*",
        })
        assert resp.json()["effect"] == "allow"

    @pytest.mark.asyncio
    async def test_deactivated_identity(self, client):
        c, resolver, tmp_path = client

        resp = await c.post("/console/identity/dids", json={
            "org": "acme", "entity_type": "agent",
        })
        did = resp.json()["did"]

        # Deactivate
        resp = await c.put(f"/console/identity/dids/{did}/deactivate")
        assert resp.status_code == 200
        assert resp.json()["status"] == "deactivated"

        # Still resolvable but marked deactivated
        resp = await c.get(f"/console/identity/dids/{did}")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_policy_crud_and_export(self, client):
        c, resolver, tmp_path = client

        # Add rules
        await c.post("/console/policy/rules", json={
            "name": "r1", "subject": "did:trusthub:acme:*", "effect": "allow",
        })
        await c.post("/console/policy/rules", json={
            "name": "r2", "subject": "did:trusthub:globex:*", "effect": "deny",
        })

        # List
        resp = await c.get("/console/policy/rules")
        rules = resp.json()["rules"]
        names = {r["name"] for r in rules}
        assert "r1" in names
        assert "r2" in names

        # Delete
        await c.delete("/console/policy/rules/r2")
        resp = await c.get("/console/policy/rules")
        names = {r["name"] for r in resp.json()["rules"]}
        assert "r2" not in names

        # Export
        resp = await c.get("/console/policy/export")
        assert resp.status_code == 200
        assert "rules" in resp.json()

    @pytest.mark.asyncio
    async def test_audit_chain_after_operations(self, client):
        c, resolver, tmp_path = client

        # Do several operations
        await c.post("/console/identity/dids", json={"org": "acme", "entity_type": "agent"})
        await c.post("/console/policy/rules", json={
            "name": "test-r", "subject": "*", "effect": "allow",
        })

        # Verify audit integrity
        resp = await c.get("/console/audit/verify")
        assert resp.json()["valid"] is True

        # Stats
        resp = await c.get("/console/audit/stats")
        assert resp.json()["total"] >= 1

    @pytest.mark.asyncio
    async def test_ledger_console_api(self, client):
        c, resolver, tmp_path = client

        # Ledger endpoints
        resp = await c.get("/console/ledger/entries")
        assert resp.status_code == 200

        resp = await c.get("/console/ledger/verify")
        assert resp.json()["valid"] is True

        resp = await c.get("/console/ledger/merkle-root")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_trust_score_via_console(self, client):
        c, resolver, tmp_path = client

        resp = await c.get("/console/ledger/scores/did:trusthub:acme:test")
        assert resp.status_code == 200
        assert "score" in resp.json()

    @pytest.mark.asyncio
    async def test_end_to_end_credential_to_score(self, client):
        c, resolver, tmp_path = client

        store = LedgerStore(tmp_path / "e2e_ledger.db")
        signer = PQCSigner(MLDSALevel.LEVEL_3)
        keypair = signer.generate_keypair()

        admin = TrustAgent.create(
            org="acme", entity_type="human", resolver=resolver,
            audit_path=tmp_path / "e2e_audit.db",
        )
        worker = TrustAgent.create(
            org="acme", entity_type="agent", resolver=resolver,
            audit_path=tmp_path / "e2e_audit.db",
        )

        # Trust proofs
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"type": "id"})
        store.append(LedgerEntryType.TRUST_PROOF, admin.did, worker.did, {"type": "hs"})

        # Credential
        cred_mgr = CredentialManager(store, signer, keypair)
        cred = cred_mgr.issue(admin.did, worker.did, "Verified")

        # W3C credential
        ci = CredentialIssuer(signer=signer, keypair=keypair, ledger_store=store)
        w3c = ci.issue(admin.did, worker.did, ["VerifiableCredential"], {"level": "high"})

        # Delegation
        deleg_mgr = DelegationManager(store)
        deleg_mgr.delegate(admin.did, worker.did, ["tool:*"])

        # Score
        scorer = TrustScorer(store)
        score = scorer.compute_score(worker.did)
        assert score.score > 0.3

        # Chain integrity
        valid, count = verify_ledger_chain(tmp_path / "e2e_ledger.db")
        assert valid is True
        assert count >= 5
