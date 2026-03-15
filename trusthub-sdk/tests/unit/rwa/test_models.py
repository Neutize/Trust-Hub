"""Tests for RWA tokenization governance models."""

from datetime import datetime, timezone

import pytest

from trusthub.rwa.models import (
    AssetType,
    ComplianceProof,
    ComplianceRule,
    GovernanceRecord,
    GovernanceStatus,
    JurisdictionConfig,
    PropertyCredential,
    RegulatoryAttestation,
    RWAToken,
    TransferDecision,
    TransferRequest,
)


class TestAssetTypeEnum:
    def test_asset_type_enum_values(self):
        assert AssetType.REAL_ESTATE == "real_estate"
        assert AssetType.SECURITIES == "securities"
        assert AssetType.COMMODITIES == "commodities"
        assert AssetType.INFRASTRUCTURE == "infrastructure"
        assert AssetType.INTELLECTUAL_PROPERTY == "intellectual_property"
        assert AssetType.PRIVATE_EQUITY == "private_equity"
        assert AssetType.DEBT_INSTRUMENTS == "debt_instruments"
        assert len(AssetType) == 7


class TestGovernanceStatusEnum:
    def test_governance_status_enum_values(self):
        assert GovernanceStatus.PENDING == "pending"
        assert GovernanceStatus.CLEARED == "cleared"
        assert GovernanceStatus.REJECTED == "rejected"
        assert GovernanceStatus.SUSPENDED == "suspended"
        assert GovernanceStatus.EXPIRED == "expired"
        assert len(GovernanceStatus) == 5


class TestJurisdictionConfig:
    def test_creation(self):
        config = JurisdictionConfig(
            jurisdiction_code="KE",
            name="Kenya",
            regulatory_body="Kenya Capital Markets Authority",
            regulatory_body_did="did:trusthub:ke:cma",
            recognized_asset_types=[AssetType.REAL_ESTATE, AssetType.SECURITIES],
            required_credentials=["kyc", "aml"],
            aml_framework="FATF",
        )
        assert config.jurisdiction_code == "KE"
        assert config.name == "Kenya"
        assert config.regulatory_body_did == "did:trusthub:ke:cma"
        assert AssetType.REAL_ESTATE in config.recognized_asset_types
        assert len(config.required_credentials) == 2

    def test_defaults(self):
        config = JurisdictionConfig(
            jurisdiction_code="AE",
            name="UAE",
            regulatory_body="ADGM",
            regulatory_body_did="did:trusthub:ae:adgm",
        )
        assert config.recognized_asset_types == []
        assert config.required_credentials == []
        assert config.aml_framework == ""
        assert config.active is True
        assert config.metadata == {}

    def test_frozen(self):
        config = JurisdictionConfig(
            jurisdiction_code="KE",
            name="Kenya",
            regulatory_body="CMA",
            regulatory_body_did="did:trusthub:ke:cma",
        )
        with pytest.raises(Exception):
            config.name = "Changed"


class TestPropertyCredential:
    def test_creation(self):
        cred = PropertyCredential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-NBI-2025-001",
            asset_description="Commercial property in Nairobi CBD",
            valuation=5_000_000.0,
            valuation_currency="KES",
        )
        assert cred.asset_type == AssetType.REAL_ESTATE
        assert cred.issuer_did == "did:trusthub:ke:cma"
        assert cred.asset_identifier == "TITLE-NBI-2025-001"
        assert cred.valuation == 5_000_000.0

    def test_defaults(self):
        cred = PropertyCredential(
            asset_type=AssetType.SECURITIES,
            issuer_did="did:issuer",
            subject_did="did:subject",
            jurisdiction="US",
            asset_identifier="ISIN-001",
        )
        assert cred.id != ""
        assert cred.asset_description == ""
        assert cred.valuation is None
        assert cred.valuation_currency == "USD"
        assert cred.credential_hash == ""
        assert cred.signature == ""
        assert cred.status == GovernanceStatus.PENDING
        assert cred.metadata == {}
        assert isinstance(cred.issued_at, datetime)

    def test_frozen(self):
        cred = PropertyCredential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:issuer",
            subject_did="did:subject",
            jurisdiction="KE",
            asset_identifier="DEED-001",
        )
        with pytest.raises(Exception):
            cred.status = GovernanceStatus.CLEARED


class TestRegulatoryAttestation:
    def test_creation(self):
        att = RegulatoryAttestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            asset_credential_id="cred-abc",
            jurisdiction="KE",
            attestation_type="kyc_cleared",
            requirements_met=["identity_verified", "source_of_funds"],
        )
        assert att.regulator_did == "did:trusthub:ke:cma"
        assert att.attestation_type == "kyc_cleared"
        assert len(att.requirements_met) == 2

    def test_defaults(self):
        att = RegulatoryAttestation(
            regulator_did="did:reg",
            subject_did="did:sub",
            asset_credential_id="cred-1",
            jurisdiction="AE",
            attestation_type="aml_cleared",
        )
        assert att.id != ""
        assert att.requirements_met == []
        assert att.expires_at is None
        assert att.signature == ""
        assert att.status == GovernanceStatus.CLEARED
        assert att.metadata == {}
        assert isinstance(att.issued_at, datetime)

    def test_frozen(self):
        att = RegulatoryAttestation(
            regulator_did="did:reg",
            subject_did="did:sub",
            asset_credential_id="cred-1",
            jurisdiction="KE",
            attestation_type="kyc_cleared",
        )
        with pytest.raises(Exception):
            att.attestation_type = "changed"


class TestComplianceProof:
    def test_creation(self):
        proof = ComplianceProof(
            transfer_id="tx-001",
            source_jurisdiction="KE",
            target_jurisdiction="AE",
            property_credential_id="cred-abc",
            attestation_ids=["att-1", "att-2"],
            policy_decisions=[{"rule": "kyc", "passed": True}],
            merkle_root="aabbcc",
            all_checks_passed=True,
        )
        assert proof.transfer_id == "tx-001"
        assert proof.source_jurisdiction == "KE"
        assert proof.target_jurisdiction == "AE"
        assert len(proof.attestation_ids) == 2
        assert proof.all_checks_passed is True

    def test_defaults(self):
        proof = ComplianceProof(
            transfer_id="tx-002",
            source_jurisdiction="US",
            target_jurisdiction="GB",
            property_credential_id="cred-xyz",
        )
        assert proof.attestation_ids == []
        assert proof.policy_decisions == []
        assert proof.merkle_root == ""
        assert proof.merkle_proof == []
        assert proof.all_checks_passed is False
        assert proof.signature == ""


class TestTransferRequest:
    def test_creation(self):
        req = TransferRequest(
            asset_credential_id="cred-abc",
            sender_did="did:trusthub:ke:owner1",
            receiver_did="did:trusthub:ae:buyer1",
            source_jurisdiction="KE",
            target_jurisdiction="AE",
        )
        assert req.sender_did == "did:trusthub:ke:owner1"
        assert req.receiver_did == "did:trusthub:ae:buyer1"
        assert req.source_jurisdiction == "KE"

    def test_defaults(self):
        req = TransferRequest(
            asset_credential_id="cred-1",
            sender_did="did:sender",
            receiver_did="did:receiver",
            source_jurisdiction="KE",
            target_jurisdiction="AE",
        )
        assert req.id != ""
        assert isinstance(req.requested_at, datetime)
        assert req.metadata == {}


class TestTransferDecision:
    def test_creation(self):
        decision = TransferDecision(
            transfer_id="tx-001",
            status=GovernanceStatus.CLEARED,
            compliance_proof_id="proof-001",
            federation_verified=True,
            source_checks=[{"rule": "kyc", "passed": True}],
            target_checks=[{"rule": "aml", "passed": True}],
        )
        assert decision.transfer_id == "tx-001"
        assert decision.status == GovernanceStatus.CLEARED
        assert decision.federation_verified is True
        assert len(decision.source_checks) == 1

    def test_defaults(self):
        decision = TransferDecision(
            transfer_id="tx-002",
            status=GovernanceStatus.REJECTED,
        )
        assert decision.compliance_proof_id == ""
        assert decision.source_checks == []
        assert decision.target_checks == []
        assert decision.federation_verified is False
        assert decision.reasons == []


class TestGovernanceRecord:
    def test_creation(self):
        rec = GovernanceRecord(
            record_type="credential_issued",
            actor_did="did:trusthub:ke:cma",
            subject_id="cred-abc",
            jurisdiction="KE",
            payload={"asset_type": "real_estate"},
            previous_hash="000",
            record_hash="aaa",
        )
        assert rec.record_type == "credential_issued"
        assert rec.actor_did == "did:trusthub:ke:cma"
        assert rec.jurisdiction == "KE"

    def test_defaults(self):
        rec = GovernanceRecord(
            record_type="transfer_evaluated",
            actor_did="did:actor",
            subject_id="tx-001",
        )
        assert rec.id != ""
        assert rec.jurisdiction == ""
        assert rec.payload == {}
        assert rec.previous_hash == ""
        assert rec.record_hash == ""
        assert rec.signature == ""
        assert isinstance(rec.created_at, datetime)


class TestRWAToken:
    def test_creation(self):
        token = RWAToken(
            asset_type=AssetType.REAL_ESTATE,
            owner_did="did:trusthub:ke:owner1",
            property_credential_id="cred-abc",
            jurisdiction="KE",
            token_standard="ERC-3643",
            chain_id="ethereum-mainnet",
            contract_address="0xabc123",
            attestation_ids=["att-1", "att-2"],
            governance_status=GovernanceStatus.CLEARED,
        )
        assert token.asset_type == AssetType.REAL_ESTATE
        assert token.owner_did == "did:trusthub:ke:owner1"
        assert token.token_standard == "ERC-3643"
        assert len(token.attestation_ids) == 2

    def test_defaults(self):
        token = RWAToken(
            asset_type=AssetType.SECURITIES,
            owner_did="did:owner",
            property_credential_id="cred-1",
            jurisdiction="US",
        )
        assert token.id != ""
        assert token.token_standard == ""
        assert token.chain_id == ""
        assert token.contract_address == ""
        assert token.attestation_ids == []
        assert token.governance_status == GovernanceStatus.PENDING
        assert token.metadata == {}

    def test_frozen(self):
        token = RWAToken(
            asset_type=AssetType.REAL_ESTATE,
            owner_did="did:owner",
            property_credential_id="cred-1",
            jurisdiction="KE",
        )
        with pytest.raises(Exception):
            token.owner_did = "did:changed"


class TestComplianceRule:
    def test_creation(self):
        rule = ComplianceRule(
            jurisdiction="KE",
            rule_type="kyc_required",
            description="KYC verification required for all asset transfers",
            parameters={"min_level": "enhanced"},
        )
        assert rule.jurisdiction == "KE"
        assert rule.rule_type == "kyc_required"
        assert rule.parameters["min_level"] == "enhanced"
        assert rule.active is True

    def test_defaults(self):
        rule = ComplianceRule(
            jurisdiction="AE",
            rule_type="aml_required",
        )
        assert rule.id != ""
        assert rule.description == ""
        assert rule.parameters == {}
        assert rule.active is True

    def test_frozen(self):
        rule = ComplianceRule(
            jurisdiction="KE",
            rule_type="kyc_required",
        )
        with pytest.raises(Exception):
            rule.active = False


class TestUniqueIds:
    def test_credentials_get_unique_ids(self):
        c1 = PropertyCredential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:i", subject_did="did:s",
            jurisdiction="KE", asset_identifier="A",
        )
        c2 = PropertyCredential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:i", subject_did="did:s",
            jurisdiction="KE", asset_identifier="A",
        )
        assert c1.id != c2.id

    def test_attestations_get_unique_ids(self):
        a1 = RegulatoryAttestation(
            regulator_did="did:r", subject_did="did:s",
            asset_credential_id="c1", jurisdiction="KE",
            attestation_type="kyc_cleared",
        )
        a2 = RegulatoryAttestation(
            regulator_did="did:r", subject_did="did:s",
            asset_credential_id="c1", jurisdiction="KE",
            attestation_type="kyc_cleared",
        )
        assert a1.id != a2.id
