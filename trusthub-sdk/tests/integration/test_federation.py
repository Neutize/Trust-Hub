"""Integration tests for federation — cross-org resolution and trust scoring."""

import pytest
from datetime import datetime, timezone, timedelta

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import LedgerEntryType, MLDSALevel
from trusthub.credentials.issuer import CredentialIssuer
from trusthub.credentials.verifier import CredentialVerifier
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import DIDNotFoundError
from trusthub.federation.models import FederationConfig
from trusthub.federation.resolver import FederatedResolver
from trusthub.identity.resolver import DIDResolver
from trusthub.ledger.scoring import TrustScorer
from trusthub.ledger.store import LedgerStore


@pytest.fixture
def two_orgs(tmp_path):
    resolver_a = DIDResolver()
    resolver_b = DIDResolver()

    admin_a = TrustAgent.create(org="acme", entity_type="human", resolver=resolver_a,
                                 audit_path=tmp_path / "a_audit.db")
    agent_a = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver_a,
                                 audit_path=tmp_path / "a_audit.db")
    admin_b = TrustAgent.create(org="globex", entity_type="human", resolver=resolver_b,
                                 audit_path=tmp_path / "b_audit.db")
    agent_b = TrustAgent.create(org="globex", entity_type="agent", resolver=resolver_b,
                                 audit_path=tmp_path / "b_audit.db")

    federated = FederatedResolver(resolver_a, "acme")
    federated.add_remote_resolver("globex", resolver_b, FederationConfig(
        org_id="acme", remote_org_id="globex", trust_level=0.7,
    ))

    return federated, admin_a, agent_a, admin_b, agent_b, resolver_a, resolver_b


class TestFederationIntegration:
    def test_resolve_both_orgs(self, two_orgs):
        fed, admin_a, agent_a, admin_b, agent_b, _, _ = two_orgs
        assert fed.resolve(agent_a.did).id == agent_a.did
        assert fed.resolve(agent_b.did).id == agent_b.did

    def test_cross_org_credential_issue_and_verify(self, two_orgs, tmp_path):
        fed, admin_a, agent_a, admin_b, agent_b, resolver_a, _ = two_orgs

        signer = PQCSigner(MLDSALevel.LEVEL_3)
        keypair = admin_a._signing_keypair

        # Acme issues credential to Globex agent
        ci = CredentialIssuer(signer=signer, keypair=keypair)
        cred = ci.issue(
            admin_a.did, agent_b.did,
            ["VerifiableCredential", "CrossOrgAccess"],
            {"access_level": "read"},
        )
        assert cred.credential_subject["id"] == agent_b.did

        # Verify using acme's resolver (issuer is acme)
        cv = CredentialVerifier(resolver=resolver_a, signer=signer)
        assert cv.verify(cred) is True

    def test_trust_score_with_cross_org_interactions(self, two_orgs, tmp_path):
        fed, admin_a, agent_a, admin_b, agent_b, _, _ = two_orgs

        store = LedgerStore(tmp_path / "cross_ledger.db")

        # Acme admin trusts Globex agent
        store.append(LedgerEntryType.TRUST_PROOF, admin_a.did, agent_b.did,
                     {"proof_type": "federation_verified"})
        store.append(LedgerEntryType.CREDENTIAL, admin_a.did, agent_b.did,
                     {"type": "cross_org_cap"})

        scorer = TrustScorer(store)
        score = scorer.compute_score(agent_b.did)
        assert score.score > 0
        assert score.components["verification"] > 0

    def test_compute_cross_org_aggregate_trust(self, two_orgs):
        fed, admin_a, agent_a, admin_b, agent_b, _, _ = two_orgs

        # Record several interactions
        fed.record_cross_org_trust(admin_a.did, admin_b.did, trust_score=0.9)
        fed.record_cross_org_trust(agent_a.did, agent_b.did, trust_score=0.8)

        score = fed.compute_cross_org_trust("globex")
        # 0.6 * 0.7 (config) + 0.4 * avg(0.9, 0.8) = 0.42 + 0.34 = 0.76
        assert 0.7 < score < 0.8

    def test_federation_trust_records_filtered(self, two_orgs):
        fed, admin_a, agent_a, admin_b, agent_b, _, _ = two_orgs

        fed.record_cross_org_trust(admin_a.did, admin_b.did, trust_score=0.9)
        fed.record_cross_org_trust(admin_a.did, agent_b.did, trust_score=0.7)

        globex_records = fed.get_cross_org_trust_records("globex")
        assert len(globex_records) == 2

        acme_records = fed.get_cross_org_trust_records("acme")
        assert len(acme_records) == 2  # same records, acme is source

    def test_unfederated_org_raises(self, two_orgs):
        fed, _, _, _, _, _, _ = two_orgs
        with pytest.raises(DIDNotFoundError):
            fed.resolve("did:trusthub:unknown:abc123abc123abc123abc123abc123ab")

    def test_bidirectional_federation(self, two_orgs, tmp_path):
        fed, _, agent_a, _, agent_b, resolver_a, resolver_b = two_orgs

        # Set up reverse federation
        fed_b = FederatedResolver(resolver_b, "globex")
        fed_b.add_remote_resolver("acme", resolver_a, FederationConfig(
            org_id="globex", remote_org_id="acme", trust_level=0.6,
        ))

        # Both directions work
        assert fed.resolve(agent_b.did).id == agent_b.did
        assert fed_b.resolve(agent_a.did).id == agent_a.did

    def test_expired_federation_blocked(self, tmp_path):
        resolver_a = DIDResolver()
        resolver_b = DIDResolver()
        TrustAgent.create(org="acme", entity_type="agent", resolver=resolver_a,
                          audit_path=tmp_path / "a.db")
        agent_b = TrustAgent.create(org="globex", entity_type="agent", resolver=resolver_b,
                                     audit_path=tmp_path / "b.db")

        fed = FederatedResolver(resolver_a, "acme")
        fed.add_remote_resolver("globex", resolver_b, FederationConfig(
            org_id="acme", remote_org_id="globex",
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        ))

        with pytest.raises(DIDNotFoundError, match="expired"):
            fed.resolve(agent_b.did)
