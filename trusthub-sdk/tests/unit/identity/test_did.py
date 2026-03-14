"""Tests for TrustHubDID."""

import pytest

from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import InvalidDIDError
from trusthub.identity.did import TrustHubDID


class TestTrustHubDID:
    def test_create_from_org_and_key(self):
        signer = PQCSigner()
        kp = signer.generate_keypair()
        did = TrustHubDID.create("acme", kp.public_key)
        assert did.org == "acme"
        assert str(did).startswith("did:trusthub:acme:")
        assert did.method == "trusthub"

    def test_parse_valid_did(self):
        signer = PQCSigner()
        kp = signer.generate_keypair()
        did1 = TrustHubDID.create("test-org", kp.public_key)
        did2 = TrustHubDID(str(did1))
        assert did1 == did2

    def test_invalid_did_rejected(self):
        with pytest.raises(InvalidDIDError):
            TrustHubDID("not-a-did")

    def test_invalid_did_wrong_method(self):
        with pytest.raises(InvalidDIDError):
            TrustHubDID("did:web:example.com")

    def test_invalid_org_uppercase(self):
        signer = PQCSigner()
        kp = signer.generate_keypair()
        # Org gets lowered automatically
        did = TrustHubDID.create("ACME", kp.public_key)
        assert did.org == "acme"

    def test_invalid_org_special_chars(self):
        with pytest.raises(InvalidDIDError):
            TrustHubDID.create("acme@corp", b"\x00" * 32)

    def test_key_id_fragment(self):
        signer = PQCSigner()
        kp = signer.generate_keypair()
        did = TrustHubDID.create("acme", kp.public_key)
        key_id = did.key_id("key-pqc-1")
        assert key_id == f"{did}#key-pqc-1"

    def test_equality(self):
        signer = PQCSigner()
        kp = signer.generate_keypair()
        did1 = TrustHubDID.create("acme", kp.public_key)
        did2 = TrustHubDID(str(did1))
        assert did1 == did2
        assert did1 == str(did1)

    def test_hash(self):
        signer = PQCSigner()
        kp = signer.generate_keypair()
        did = TrustHubDID.create("acme", kp.public_key)
        d = {did: "value"}
        assert d[did] == "value"

    def test_different_keys_different_dids(self):
        signer = PQCSigner()
        kp1 = signer.generate_keypair()
        kp2 = signer.generate_keypair()
        did1 = TrustHubDID.create("acme", kp1.public_key)
        did2 = TrustHubDID.create("acme", kp2.public_key)
        assert did1 != did2
