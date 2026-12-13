from types import SimpleNamespace

import pytest

from trusthub.adr.detector import BehaviorMonitor
from trusthub.adr.responder import IncidentResponder
from trusthub.agent.trust_agent import TrustAgent
from trusthub.identity.resolver import DIDResolver
from trusthub.ledger.store import LedgerStore
from trusthub.vault import KnownValuesResolver, PatternResolver, TrustVault


@pytest.fixture
def world(tmp_path):
    """A small deployment: an agent, two people, the service identity and threat detection."""
    resolver = DIDResolver()

    def identity(entity_type):
        return TrustAgent.create(
            org="acme", entity_type=entity_type, resolver=resolver,
            audit_path=tmp_path / "audit.db",
        )

    responder = IncidentResponder(BehaviorMonitor(path=tmp_path / "adr.db"))
    service = identity("organization")

    def vault(**options):
        return TrustVault(
            service=service,
            resolver=resolver,
            ledger=LedgerStore(path=tmp_path / "ledger.db"),
            responder=responder,
            resolvers=options.pop("resolvers", None) or [
                PatternResolver(),
                KnownValuesResolver({"ORG": ["Acme Defense Corp"], "PERSON": ["Maria Delgado"]}),
            ],
            **options,
        )

    return SimpleNamespace(
        dir=tmp_path, resolver=resolver, responder=responder, identity=identity,
        service=service, agent=identity("agent"), alice=identity("human"),
        bob=identity("human"), vault=vault,
    )
