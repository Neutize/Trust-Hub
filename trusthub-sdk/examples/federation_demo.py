"""Federation Demo — cross-organization trust resolution.

Demonstrates two organizations setting up a federation agreement
and resolving each other's DIDs with trust scoring.
"""

from pathlib import Path
from tempfile import mkdtemp

from trusthub.agent.trust_agent import TrustAgent
from trusthub.federation.models import FederationConfig
from trusthub.federation.resolver import FederatedResolver
from trusthub.identity.resolver import DIDResolver


def main():
    tmp = Path(mkdtemp())

    # Org A: Acme Corp
    resolver_a = DIDResolver()
    agent_a1 = TrustAgent.create(
        org="acme", entity_type="human", resolver=resolver_a,
        audit_path=tmp / "audit_a.db",
    )
    agent_a2 = TrustAgent.create(
        org="acme", entity_type="agent", resolver=resolver_a,
        audit_path=tmp / "audit_a.db",
    )

    # Org B: Globex Corp
    resolver_b = DIDResolver()
    agent_b1 = TrustAgent.create(
        org="globex", entity_type="human", resolver=resolver_b,
        audit_path=tmp / "audit_b.db",
    )
    agent_b2 = TrustAgent.create(
        org="globex", entity_type="agent", resolver=resolver_b,
        audit_path=tmp / "audit_b.db",
    )

    print(f"Acme agents:  {agent_a1.did[:40]}..., {agent_a2.did[:40]}...")
    print(f"Globex agents: {agent_b1.did[:40]}..., {agent_b2.did[:40]}...")

    # Set up federation
    config = FederationConfig(
        org_id="acme",
        remote_org_id="globex",
        trust_level=0.8,
        allowed_capabilities=["tool:search", "tool:calculator"],
        max_delegation_depth=2,
    )

    federated = FederatedResolver(local_resolver=resolver_a, local_org="acme")
    federated.add_remote_resolver("globex", resolver_b, config=config)

    print(f"\n[+] Federation established: acme <-> globex (trust: {config.trust_level})")
    print(f"    Federated orgs: {federated.list_federated_orgs()}")

    # Resolve cross-org DID
    doc = federated.resolve(agent_b1.did)
    print(f"\n[+] Resolved Globex DID: {doc.id[:50]}...")

    # Record trust interactions
    federated.record_cross_org_trust(
        agent_a1.did, agent_b1.did,
        trust_type="credential_exchange", trust_score=0.9,
    )
    federated.record_cross_org_trust(
        agent_a2.did, agent_b2.did,
        trust_type="delegation", trust_score=0.7,
    )

    # Compute aggregate trust
    trust_score = federated.compute_cross_org_trust("globex")
    print(f"\n[+] Aggregate cross-org trust with Globex: {trust_score:.4f}")

    records = federated.get_cross_org_trust_records("globex")
    print(f"    Trust interactions: {len(records)}")

    print("\nDone!")


if __name__ == "__main__":
    main()
