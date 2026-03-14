"""Tests for the federated DID resolver."""

import pytest
from datetime import datetime, timezone, timedelta

from trusthub.agent.trust_agent import TrustAgent
from trusthub.exceptions import DIDNotFoundError
from trusthub.federation.models import FederationConfig
from trusthub.federation.resolver import FederatedResolver
from trusthub.identity.resolver import DIDResolver


@pytest.fixture
def setup(tmp_path):
    """Set up two orgs with their own resolvers."""
    resolver_a = DIDResolver()
    resolver_b = DIDResolver()

    agent_a = TrustAgent.create(
        org="acme", entity_type="agent", resolver=resolver_a,
        audit_path=tmp_path / "audit_a.db",
    )
    agent_b = TrustAgent.create(
        org="globex", entity_type="agent", resolver=resolver_b,
        audit_path=tmp_path / "audit_b.db",
    )

    federated = FederatedResolver(local_resolver=resolver_a, local_org="acme")
    federated.add_remote_resolver("globex", resolver_b)

    return federated, agent_a, agent_b, resolver_a, resolver_b


class TestFederatedResolver:
    def test_resolve_local_did(self, setup):
        federated, agent_a, agent_b, _, _ = setup
        doc = federated.resolve(agent_a.did)
        assert doc.id == agent_a.did

    def test_resolve_remote_did(self, setup):
        federated, agent_a, agent_b, _, _ = setup
        doc = federated.resolve(agent_b.did)
        assert doc.id == agent_b.did

    def test_resolve_unknown_org_raises(self, setup):
        federated, _, _, _, _ = setup
        with pytest.raises(DIDNotFoundError, match="No resolver configured"):
            federated.resolve("did:trusthub:unknown:abc123abc123abc123abc123abc123ab")

    def test_is_federated(self, setup):
        federated, _, _, _, _ = setup
        assert federated.is_federated("globex") is True
        assert federated.is_federated("unknown") is False

    def test_list_federated_orgs(self, setup):
        federated, _, _, _, _ = setup
        assert federated.list_federated_orgs() == ["globex"]

    def test_get_federation_config(self, setup):
        federated, _, _, _, _ = setup
        config = federated.get_federation_config("globex")
        assert config is not None
        assert config.remote_org_id == "globex"
        assert config.org_id == "acme"

    def test_custom_federation_config(self, tmp_path):
        resolver_a = DIDResolver()
        resolver_b = DIDResolver()
        TrustAgent.create(org="acme", entity_type="agent", resolver=resolver_a, audit_path=tmp_path / "a.db")
        TrustAgent.create(org="globex", entity_type="agent", resolver=resolver_b, audit_path=tmp_path / "b.db")

        config = FederationConfig(
            org_id="acme",
            remote_org_id="globex",
            trust_level=0.9,
            allowed_capabilities=["tool:search"],
            max_delegation_depth=1,
        )
        federated = FederatedResolver(resolver_a, "acme")
        federated.add_remote_resolver("globex", resolver_b, config=config)

        retrieved = federated.get_federation_config("globex")
        assert retrieved.trust_level == 0.9
        assert retrieved.allowed_capabilities == ["tool:search"]

    def test_expired_federation_raises(self, tmp_path):
        resolver_a = DIDResolver()
        resolver_b = DIDResolver()
        TrustAgent.create(org="acme", entity_type="agent", resolver=resolver_a, audit_path=tmp_path / "a.db")
        agent_b = TrustAgent.create(org="globex", entity_type="agent", resolver=resolver_b, audit_path=tmp_path / "b.db")

        config = FederationConfig(
            org_id="acme",
            remote_org_id="globex",
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        )
        federated = FederatedResolver(resolver_a, "acme")
        federated.add_remote_resolver("globex", resolver_b, config=config)

        with pytest.raises(DIDNotFoundError, match="expired"):
            federated.resolve(agent_b.did)

    def test_record_cross_org_trust(self, setup):
        federated, agent_a, agent_b, _, _ = setup
        record = federated.record_cross_org_trust(
            agent_a.did, agent_b.did,
            trust_type="credential_exchange",
            trust_score=0.8,
        )
        assert record.source_org == "acme"
        assert record.target_org == "globex"
        assert record.trust_score == 0.8

    def test_get_cross_org_records(self, setup):
        federated, agent_a, agent_b, _, _ = setup
        federated.record_cross_org_trust(agent_a.did, agent_b.did, trust_score=0.7)
        federated.record_cross_org_trust(agent_a.did, agent_b.did, trust_score=0.9)

        records = federated.get_cross_org_trust_records()
        assert len(records) == 2

        records_globex = federated.get_cross_org_trust_records("globex")
        assert len(records_globex) == 2

    def test_compute_cross_org_trust_no_records(self, setup):
        federated, _, _, _, _ = setup
        # Default config trust_level is 0.5
        score = federated.compute_cross_org_trust("globex")
        assert score == 0.5

    def test_compute_cross_org_trust_with_records(self, setup):
        federated, agent_a, agent_b, _, _ = setup
        federated.record_cross_org_trust(agent_a.did, agent_b.did, trust_score=1.0)

        score = federated.compute_cross_org_trust("globex")
        # 0.6 * 0.5 (config) + 0.4 * 1.0 (interaction) = 0.7
        assert score == 0.7
