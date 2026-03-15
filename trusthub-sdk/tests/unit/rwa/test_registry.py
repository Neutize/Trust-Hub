"""Tests for the RWA jurisdiction registry."""

import pytest

from trusthub.rwa.models import AssetType, JurisdictionConfig
from trusthub.rwa.registry import JurisdictionRegistry


def _jurisdiction(code: str, name: str, **overrides) -> JurisdictionConfig:
    defaults = dict(
        jurisdiction_code=code,
        name=name,
        regulatory_body=f"{name} CMA",
        regulatory_body_did=f"did:trusthub:{code.lower()}:cma",
    )
    defaults.update(overrides)
    return JurisdictionConfig(**defaults)


@pytest.fixture
def registry():
    return JurisdictionRegistry()


@pytest.fixture
def kenya():
    return _jurisdiction(
        "KE", "Kenya",
        recognized_asset_types=[AssetType.REAL_ESTATE, AssetType.SECURITIES],
        required_credentials=["kyc", "aml"],
        aml_framework="FATF",
    )


@pytest.fixture
def uae():
    return _jurisdiction(
        "AE", "UAE",
        recognized_asset_types=[AssetType.REAL_ESTATE, AssetType.INFRASTRUCTURE],
        required_credentials=["kyc", "aml", "valuation"],
        aml_framework="FATF",
    )


class TestRegisterJurisdiction:
    def test_register_jurisdiction(self, registry, kenya):
        result = registry.register(kenya)
        assert result.jurisdiction_code == "KE"
        assert registry.get("KE") is not None

    def test_register_duplicate_jurisdiction(self, registry, kenya):
        registry.register(kenya)
        updated = _jurisdiction("KE", "Kenya Updated", regulatory_body="New CMA")
        registry.register(updated)
        assert registry.get("KE").name == "Kenya Updated"


class TestGetJurisdiction:
    def test_get_jurisdiction(self, registry, kenya):
        registry.register(kenya)
        got = registry.get("KE")
        assert got is not None
        assert got.jurisdiction_code == "KE"
        assert got.name == "Kenya"

    def test_get_nonexistent_jurisdiction(self, registry):
        assert registry.get("XX") is None


class TestListJurisdictions:
    def test_list_all_jurisdictions(self, registry, kenya, uae):
        registry.register(kenya)
        registry.register(uae)
        all_j = registry.list_all()
        assert len(all_j) == 2
        codes = {j.jurisdiction_code for j in all_j}
        assert codes == {"KE", "AE"}

    def test_list_empty(self, registry):
        assert registry.list_all() == []


class TestTrustRelationships:
    def test_establish_trust(self, registry, kenya, uae):
        registry.register(kenya)
        registry.register(uae)
        result = registry.establish_trust("KE", "AE")
        assert result["source"] == "KE"
        assert result["target"] == "AE"
        assert result["trust_level"] == "mutual"

    def test_check_trust_bidirectional(self, registry, kenya, uae):
        registry.register(kenya)
        registry.register(uae)
        registry.establish_trust("KE", "AE", trust_level="mutual")
        assert registry.check_trust("KE", "AE") is True
        assert registry.check_trust("AE", "KE") is True

    def test_check_trust_one_way(self, registry, kenya, uae):
        registry.register(kenya)
        registry.register(uae)
        registry.establish_trust("KE", "AE", trust_level="one_way")
        assert registry.check_trust("KE", "AE") is True
        assert registry.check_trust("AE", "KE") is False

    def test_check_trust_nonexistent(self, registry, kenya):
        registry.register(kenya)
        assert registry.check_trust("KE", "US") is False

    def test_establish_trust_unregistered_source(self, registry, kenya):
        registry.register(kenya)
        with pytest.raises(ValueError, match="not registered"):
            registry.establish_trust("XX", "KE")

    def test_establish_trust_unregistered_target(self, registry, kenya):
        registry.register(kenya)
        with pytest.raises(ValueError, match="not registered"):
            registry.establish_trust("KE", "XX")

    def test_revoke_trust(self, registry, kenya, uae):
        registry.register(kenya)
        registry.register(uae)
        registry.establish_trust("KE", "AE", trust_level="mutual")
        assert registry.check_trust("KE", "AE") is True
        registry.revoke_trust("KE", "AE")
        assert registry.check_trust("KE", "AE") is False
        assert registry.check_trust("AE", "KE") is False

    def test_revoke_one_way_trust(self, registry, kenya, uae):
        registry.register(kenya)
        registry.register(uae)
        registry.establish_trust("KE", "AE", trust_level="one_way")
        registry.revoke_trust("KE", "AE")
        assert registry.check_trust("KE", "AE") is False

    def test_get_trust_relationship(self, registry, kenya, uae):
        registry.register(kenya)
        registry.register(uae)
        registry.establish_trust("KE", "AE", recognized_credentials=["kyc", "aml"])
        rel = registry.get_trust_relationship("KE", "AE")
        assert rel is not None
        assert rel["recognized_credentials"] == ["kyc", "aml"]

    def test_get_trust_relationship_nonexistent(self, registry):
        assert registry.get_trust_relationship("KE", "AE") is None
