"""Tests for the RWA compliance engine."""

from datetime import datetime, timedelta, timezone

import pytest

from trusthub.rwa.compliance import ComplianceEngine
from trusthub.rwa.models import (
    AssetType,
    ComplianceRule,
    GovernanceStatus,
    JurisdictionConfig,
    PropertyCredential,
    RegulatoryAttestation,
    TransferRequest,
)
from trusthub.rwa.registry import JurisdictionRegistry


def _jurisdiction(code: str, name: str, **kw) -> JurisdictionConfig:
    defaults = dict(
        jurisdiction_code=code,
        name=name,
        regulatory_body=f"{name} CMA",
        regulatory_body_did=f"did:trusthub:{code.lower()}:cma",
    )
    defaults.update(kw)
    return JurisdictionConfig(**defaults)


def _credential(**overrides) -> PropertyCredential:
    defaults = dict(
        asset_type=AssetType.REAL_ESTATE,
        issuer_did="did:trusthub:ke:cma",
        subject_did="did:trusthub:ke:owner1",
        jurisdiction="KE",
        asset_identifier="TITLE-NBI-001",
        status=GovernanceStatus.CLEARED,
    )
    defaults.update(overrides)
    return PropertyCredential(**defaults)


def _attestation(**overrides) -> RegulatoryAttestation:
    defaults = dict(
        regulator_did="did:trusthub:ke:cma",
        subject_did="did:trusthub:ke:owner1",
        asset_credential_id="cred-abc",
        jurisdiction="KE",
        attestation_type="kyc_cleared",
        status=GovernanceStatus.CLEARED,
    )
    defaults.update(overrides)
    return RegulatoryAttestation(**defaults)


def _transfer(**overrides) -> TransferRequest:
    defaults = dict(
        asset_credential_id="cred-abc",
        sender_did="did:trusthub:ke:owner1",
        receiver_did="did:trusthub:ae:buyer1",
        source_jurisdiction="KE",
        target_jurisdiction="AE",
    )
    defaults.update(overrides)
    return TransferRequest(**defaults)


@pytest.fixture
def registry():
    reg = JurisdictionRegistry()
    reg.register(_jurisdiction(
        "KE", "Kenya",
        recognized_asset_types=[AssetType.REAL_ESTATE],
        required_credentials=["kyc", "aml"],
    ))
    reg.register(_jurisdiction(
        "AE", "UAE",
        recognized_asset_types=[AssetType.REAL_ESTATE, AssetType.INFRASTRUCTURE],
        required_credentials=["kyc", "aml", "valuation"],
    ))
    reg.establish_trust("KE", "AE", trust_level="mutual")
    return reg


@pytest.fixture
def engine(registry):
    ce = ComplianceEngine(registry=registry)
    ce.add_rule("KE", ComplianceRule(
        jurisdiction="KE",
        rule_type="kyc_required",
        description="KYC required for Kenya",
    ))
    ce.add_rule("KE", ComplianceRule(
        jurisdiction="KE",
        rule_type="aml_required",
        description="AML required for Kenya",
    ))
    ce.add_rule("AE", ComplianceRule(
        jurisdiction="AE",
        rule_type="kyc_required",
        description="KYC required for UAE",
    ))
    ce.add_rule("AE", ComplianceRule(
        jurisdiction="AE",
        rule_type="aml_required",
        description="AML required for UAE",
    ))
    return ce


class TestAddRule:
    def test_add_compliance_rule(self, registry):
        ce = ComplianceEngine(registry=registry)
        rule = ComplianceRule(
            jurisdiction="KE",
            rule_type="kyc_required",
            description="KYC check",
        )
        ce.add_rule("KE", rule)
        # Verify rule was added by evaluating a credential
        cred = _credential(jurisdiction="KE")
        results = ce.evaluate_credential(cred)
        rule_types = [r["rule_type"] for r in results]
        assert "kyc_required" in rule_types

    def test_compliance_rule_types(self, registry):
        ce = ComplianceEngine(registry=registry)
        for rule_type in ["kyc_required", "aml_required", "valuation_cap", "asset_type_restriction"]:
            ce.add_rule("KE", ComplianceRule(
                jurisdiction="KE",
                rule_type=rule_type,
            ))
        cred = _credential(jurisdiction="KE")
        results = ce.evaluate_credential(cred)
        evaluated_types = [r["rule_type"] for r in results]
        assert "kyc_required" in evaluated_types
        assert "valuation_cap" in evaluated_types


class TestEvaluateCredential:
    def test_evaluate_credential_valid(self, engine):
        cred = _credential(jurisdiction="KE")
        results = engine.evaluate_credential(cred)
        assert isinstance(results, list)
        assert len(results) > 0
        # All checks should pass for a valid credential in a registered jurisdiction
        assert all(r["passed"] for r in results)

    def test_evaluate_credential_missing_jurisdiction(self, registry):
        ce = ComplianceEngine(registry=registry)
        cred = _credential(jurisdiction="XX")  # unregistered jurisdiction
        results = ce.evaluate_credential(cred)
        assert any(not r["passed"] for r in results)
        # Should specifically fail on jurisdiction check
        failed = [r for r in results if not r["passed"]]
        assert any("jurisdiction" in r.get("reason", "").lower() for r in failed)

    def test_evaluate_credential_unrecognized_asset_type(self, registry):
        ce = ComplianceEngine(registry=registry)
        # Kenya only recognizes REAL_ESTATE
        cred = _credential(jurisdiction="KE", asset_type=AssetType.COMMODITIES)
        results = ce.evaluate_credential(cred)
        failed = [r for r in results if not r["passed"]]
        assert len(failed) > 0
        assert any("asset type" in r.get("reason", "").lower() for r in failed)

    def test_evaluate_credential_valuation_cap(self, registry):
        ce = ComplianceEngine(registry=registry)
        ce.add_rule("KE", ComplianceRule(
            jurisdiction="KE",
            rule_type="valuation_cap",
            parameters={"max_value": 1_000_000},
        ))
        # Credential exceeds cap
        cred = _credential(jurisdiction="KE", valuation=2_000_000.0)
        results = ce.evaluate_credential(cred)
        cap_results = [r for r in results if r["rule_type"] == "valuation_cap"]
        assert len(cap_results) == 1
        assert cap_results[0]["passed"] is False


class TestEvaluateTransfer:
    def test_evaluate_transfer_both_jurisdictions_pass(self, engine):
        cred = _credential(jurisdiction="KE")
        request = _transfer(asset_credential_id=cred.id)
        attestations = [
            _attestation(asset_credential_id=cred.id, jurisdiction="KE"),
            _attestation(asset_credential_id=cred.id, jurisdiction="AE"),
        ]
        decision = engine.evaluate_transfer(request, cred, attestations)
        assert decision.status == GovernanceStatus.CLEARED
        assert decision.federation_verified is True

    def test_evaluate_transfer_source_fails(self, engine):
        # Credential with non-cleared status should fail source check
        cred = _credential(jurisdiction="KE", status=GovernanceStatus.PENDING)
        request = _transfer(asset_credential_id=cred.id)
        attestations = [
            _attestation(asset_credential_id=cred.id, jurisdiction="KE"),
            _attestation(asset_credential_id=cred.id, jurisdiction="AE"),
        ]
        decision = engine.evaluate_transfer(request, cred, attestations)
        assert decision.status == GovernanceStatus.REJECTED

    def test_evaluate_transfer_target_fails(self, engine, registry):
        # Register a jurisdiction that doesn't recognize the asset type
        registry.register(_jurisdiction(
            "SG", "Singapore",
            recognized_asset_types=[AssetType.SECURITIES],  # only securities
        ))
        registry.establish_trust("KE", "SG", trust_level="mutual")
        cred = _credential(jurisdiction="KE")  # REAL_ESTATE
        request = _transfer(
            asset_credential_id=cred.id,
            target_jurisdiction="SG",
        )
        attestations = [
            _attestation(asset_credential_id=cred.id, jurisdiction="KE"),
        ]
        decision = engine.evaluate_transfer(request, cred, attestations)
        assert decision.status == GovernanceStatus.REJECTED

    def test_evaluate_transfer_no_federation(self, registry):
        """Transfer between jurisdictions without a trust relationship fails."""
        registry.register(_jurisdiction("SG", "Singapore"))
        ce = ComplianceEngine(registry=registry)
        cred = _credential(jurisdiction="KE")
        request = _transfer(
            asset_credential_id=cred.id,
            target_jurisdiction="SG",
        )
        decision = ce.evaluate_transfer(request, cred, [])
        assert decision.status == GovernanceStatus.REJECTED
        assert decision.federation_verified is False

    def test_evaluate_transfer_expired_attestation(self, engine):
        cred = _credential(jurisdiction="KE")
        expired_att = _attestation(
            asset_credential_id=cred.id,
            attestation_type="kyc_cleared",
            jurisdiction="KE",
            status=GovernanceStatus.EXPIRED,
        )
        valid_att = _attestation(
            asset_credential_id=cred.id,
            attestation_type="aml_cleared",
            jurisdiction="AE",
        )
        request = _transfer(asset_credential_id=cred.id)
        decision = engine.evaluate_transfer(request, cred, [expired_att, valid_att])
        assert decision.status == GovernanceStatus.REJECTED

    def test_evaluate_transfer_missing_attestation(self, engine):
        cred = _credential(jurisdiction="KE")
        request = _transfer(asset_credential_id=cred.id)
        # No attestations at all
        decision = engine.evaluate_transfer(request, cred, [])
        assert decision.status == GovernanceStatus.REJECTED
