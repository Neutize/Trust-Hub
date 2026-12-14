"""The same agent after a restart."""

from __future__ import annotations

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from trusthub.agent.trust_agent import TrustAgent
from trusthub.exceptions import InvalidDIDError, InvalidPassphraseError, TrustHubError
from trusthub.identity.resolver import DIDResolver


@pytest.fixture
def path(tmp_path):
    return tmp_path / "keys.db"


def open_agent(path, passphrase="correct horse", org="acme", **more):
    return TrustAgent.open(path, passphrase, org, audit_path=path.parent / "audit.db", **more)


@pytest.mark.parametrize("level", [2, 3, 5])
def test_it_is_the_same_agent_after_a_restart(path, level):
    before = open_agent(path, security_level=level, entity_type="agent", capabilities=["read"])
    signed = before.sign_message(b"hello")
    resolver = DIDResolver()
    after = open_agent(path, resolver=resolver)
    assert after.did == before.did and after.did_document == before.did_document
    assert after.security_level == level
    assert resolver.resolve(after.did).trust_hub.capabilities == ["read"]
    other = TrustAgent.create("partner", security_level=level, resolver=resolver, audit_path=path.parent / "b.db")
    assert other.verify_message(signed, after.did)
    assert other.verify_message(after.sign_message(b"again"), before.did)


def test_the_key_exchange_key_survives_too(path):
    before, after = open_agent(path), open_agent(path)
    assert after._kem_keypair.secret_key == before._kem_keypair.secret_key
    assert after.kem_public_key == before.kem_public_key


def test_a_wrong_passphrase_is_refused(path):
    open_agent(path)
    with pytest.raises(InvalidPassphraseError):
        open_agent(path, "wrong")


def test_private_keys_are_not_readable_in_the_file(path):
    agent = open_agent(path)
    data = b"".join(f.read_bytes() for f in path.parent.iterdir())
    for secret in (agent._signing_keypair.secret_key, agent._kem_keypair.secret_key):
        assert secret not in data and secret.hex().encode() not in data


def test_another_organization_is_refused(path):
    open_agent(path)
    with pytest.raises(InvalidDIDError, match="belongs to 'acme'"):
        open_agent(path, org="other")


def test_several_identities_in_one_file(path):
    a, b = open_agent(path, label="a"), open_agent(path, label="b")
    assert a.did != b.did and open_agent(path, label="a").did == a.did


@pytest.mark.parametrize("change", [
    "UPDATE identities SET document_json = replace(document_json, 'agent', 'human')",
    "UPDATE identities SET label = CASE label WHEN 'a' THEN 'x' ELSE 'a' END",
])
def test_a_changed_file_is_refused(path, change):
    """Swapping documents or labels must not give an agent another identity or more rights."""
    open_agent(path, label="a"), open_agent(path, label="b")
    with sqlite3.connect(path) as db:
        db.execute(change)
    with pytest.raises(TrustHubError):
        open_agent(path, label="a")


def test_many_workers_starting_at_once_get_one_identity(path):
    open_agent(path, label="first")
    with ThreadPoolExecutor(6) as pool:
        dids = set(pool.map(lambda _: open_agent(path, label="x").did, range(6)))
    assert len(dids) == 1
