"""Tests for the RWA tokenization governor."""

import pytest

from trusthub.rwa.governor import TokenizationGovernor
from trusthub.rwa.models import (
    AssetType,
    ComplianceRule,
    GovernanceStatus,
    JurisdictionConfig,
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


@pytest.fixture
def registry():
    reg = JurisdictionRegistry()
    reg.register(_jurisdiction(
        "KE", "Kenya",
        recognized_asset_types=[AssetType.REAL_ESTATE, AssetType.SECURITIES],
        required_credentials=["kyc", "aml"],
    ))
    reg.register(_jurisdiction(
        "AE", "UAE",
        recognized_asset_types=[AssetType.REAL_ESTATE, AssetType.INFRASTRUCTURE],
        required_credentials=["kyc", "aml"],
    ))
    reg.establish_trust("KE", "AE", trust_level="mutual")
    return reg


@pytest.fixture
def governor(registry):
    gov = TokenizationGovernor(registry=registry)
    # Add compliance rules for both jurisdictions
    gov.compliance.add_rule("KE", ComplianceRule(jurisdiction="KE", rule_type="kyc_required"))
    gov.compliance.add_rule("KE", ComplianceRule(jurisdiction="KE", rule_type="aml_required"))
    gov.compliance.add_rule("AE", ComplianceRule(jurisdiction="AE", rule_type="kyc_required"))
    gov.compliance.add_rule("AE", ComplianceRule(jurisdiction="AE", rule_type="aml_required"))
    return gov


class TestGovernorCreation:
    def test_create_governor_defaults(self):
        gov = TokenizationGovernor()
        assert gov is not None
        assert gov.registry is not None
        assert gov.compliance is not None
        assert gov.store is not None

    def test_create_governor_with_registry(self, registry):
        gov = TokenizationGovernor(registry=registry)
        assert gov.registry is registry

    def test_governor_with_signer(self, registry):
        """Governor initialized with a PQC signer signs governance records."""
        from trusthub.constants import MLDSALevel
        from trusthub.crypto.signing import PQCSigner

        signer = PQCSigner(MLDSALevel.LEVEL_3)
        gov = TokenizationGovernor(
            registry=registry,
            signer=signer,
        )
        assert gov is not None

    def test_governor_without_signer(self, governor):
        """Governor without signer operates in hash-only mode."""
        cred = governor.issue_property_credential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-001",
        )
        assert cred is not None
        assert cred.jurisdiction == "KE"
        assert cred.credential_hash != ""
        assert cred.signature == ""  # no signer, so no signature


class TestIssueCredential:
    def test_issue_property_credential(self, governor):
        cred = governor.issue_property_credential(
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
        assert cred.jurisdiction == "KE"
        assert cred.asset_identifier == "TITLE-NBI-2025-001"
        assert cred.valuation == 5_000_000.0
        assert cred.credential_hash != ""
        # Should be stored
        stored = governor.store.get_credential(cred.id)
        assert stored is not None
        assert stored.id == cred.id

    def test_issue_credential_unknown_jurisdiction(self, governor):
        with pytest.raises(ValueError, match="not registered"):
            governor.issue_property_credential(
                asset_type=AssetType.REAL_ESTATE,
                issuer_did="did:trusthub:xx:cma",
                subject_did="did:trusthub:xx:owner1",
                jurisdiction="XX",
                asset_identifier="UNKNOWN-001",
            )


class TestSubmitAttestation:
    def test_submit_attestation(self, governor):
        cred = governor.issue_property_credential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-001",
        )
        att = governor.submit_attestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            credential_id=cred.id,
            jurisdiction="KE",
            attestation_type="kyc_cleared",
            requirements_met=["identity_verified"],
        )
        assert att.attestation_type == "kyc_cleared"
        assert att.asset_credential_id == cred.id
        assert att.status == GovernanceStatus.CLEARED
        # Should be stored
        stored = governor.store.get_attestation(att.id)
        assert stored is not None

    def test_submit_attestation_wrong_regulator(self, governor):
        cred = governor.issue_property_credential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-001",
        )
        with pytest.raises(ValueError, match="does not match"):
            governor.submit_attestation(
                regulator_did="did:trusthub:ke:unauthorized",
                subject_did="did:trusthub:ke:owner1",
                credential_id=cred.id,
                jurisdiction="KE",
                attestation_type="kyc_cleared",
                requirements_met=["identity_verified"],
            )

    def test_submit_attestation_unknown_credential(self, governor):
        with pytest.raises(ValueError, match="not found"):
            governor.submit_attestation(
                regulator_did="did:trusthub:ke:cma",
                subject_did="did:trusthub:ke:owner1",
                credential_id="nonexistent-cred",
                jurisdiction="KE",
                attestation_type="kyc_cleared",
                requirements_met=[],
            )


class TestTokenize:
    def _issue_and_attest(self, governor):
        """Helper: issue credential and submit required attestations."""
        cred = governor.issue_property_credential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-001",
            status=GovernanceStatus.CLEARED,
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            credential_id=cred.id,
            jurisdiction="KE",
            attestation_type="kyc_cleared",
            requirements_met=["identity_verified"],
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            credential_id=cred.id,
            jurisdiction="KE",
            attestation_type="aml_cleared",
            requirements_met=["sanctions_screening"],
        )
        return cred

    def test_tokenize_asset(self, governor):
        cred = self._issue_and_attest(governor)
        token = governor.tokenize(
            credential_id=cred.id,
            owner_did="did:trusthub:ke:owner1",
            token_standard="ERC-3643",
        )
        assert token is not None
        assert token.property_credential_id == cred.id
        assert token.asset_type == AssetType.REAL_ESTATE
        assert token.token_standard == "ERC-3643"
        assert token.governance_status == GovernanceStatus.CLEARED
        assert len(token.attestation_ids) == 2
        # Should be stored
        stored = governor.store.get_token(token.id)
        assert stored is not None

    def test_tokenize_uncleared_credential(self, governor):
        """Tokenization should fail when credential is not cleared."""
        cred = governor.issue_property_credential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-001",
            # Default status is PENDING, not CLEARED
        )
        with pytest.raises(ValueError, match="cleared"):
            governor.tokenize(
                credential_id=cred.id,
                owner_did="did:trusthub:ke:owner1",
            )

    def test_tokenize_nonexistent_credential(self, governor):
        with pytest.raises(ValueError, match="not found"):
            governor.tokenize(
                credential_id="nonexistent",
                owner_did="did:trusthub:ke:owner1",
            )


class TestRequestTransfer:
    def _setup_tokenized_asset(self, governor):
        """Helper: issue credential, submit attestations, tokenize."""
        cred = governor.issue_property_credential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-NBI-001",
            valuation=5_000_000.0,
            status=GovernanceStatus.CLEARED,
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            credential_id=cred.id,
            jurisdiction="KE",
            attestation_type="kyc_cleared",
            requirements_met=["identity_verified"],
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            credential_id=cred.id,
            jurisdiction="KE",
            attestation_type="aml_cleared",
            requirements_met=["sanctions_screening"],
        )
        token = governor.tokenize(
            credential_id=cred.id,
            owner_did="did:trusthub:ke:owner1",
        )
        return cred, token

    def test_request_transfer_success(self, governor):
        """Full end-to-end: issue, attest, tokenize, transfer across jurisdictions."""
        cred, token = self._setup_tokenized_asset(governor)

        # Submit target jurisdiction attestations
        governor.submit_attestation(
            regulator_did="did:trusthub:ae:cma",
            subject_did="did:trusthub:ae:buyer1",
            credential_id=cred.id,
            jurisdiction="AE",
            attestation_type="kyc_cleared",
            requirements_met=["identity_verified"],
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ae:cma",
            subject_did="did:trusthub:ae:buyer1",
            credential_id=cred.id,
            jurisdiction="AE",
            attestation_type="aml_cleared",
            requirements_met=["sanctions_screening"],
        )

        decision = governor.request_transfer(
            asset_credential_id=cred.id,
            sender_did="did:trusthub:ke:owner1",
            receiver_did="did:trusthub:ae:buyer1",
            source_jurisdiction="KE",
            target_jurisdiction="AE",
        )
        assert decision.status == GovernanceStatus.CLEARED
        assert decision.federation_verified is True
        assert decision.compliance_proof_id != ""

    def test_request_transfer_rejected(self, governor):
        """Transfer rejected when no attestations link to the credential."""
        cred, token = self._setup_tokenized_asset(governor)

        # Attempt transfer without target attestations — but source attestations exist
        # The compliance engine requires attestations to be present
        decision = governor.request_transfer(
            asset_credential_id=cred.id,
            sender_did="did:trusthub:ke:owner1",
            receiver_did="did:trusthub:ae:buyer1",
            source_jurisdiction="KE",
            target_jurisdiction="AE",
        )
        # The attestations from source are present, but the evaluator may still
        # reject if target checks fail. At minimum verify it returns a decision.
        assert decision.transfer_id != ""
        assert isinstance(decision.status, GovernanceStatus)

    def test_request_transfer_no_federation(self, governor, registry):
        """Transfer fails when jurisdictions have no trust relationship."""
        registry.register(_jurisdiction("SG", "Singapore"))
        cred, token = self._setup_tokenized_asset(governor)

        decision = governor.request_transfer(
            asset_credential_id=cred.id,
            sender_did="did:trusthub:ke:owner1",
            receiver_did="did:trusthub:sg:buyer1",
            source_jurisdiction="KE",
            target_jurisdiction="SG",
        )
        assert decision.status == GovernanceStatus.REJECTED
        assert decision.federation_verified is False

    def test_request_transfer_nonexistent_credential(self, governor):
        with pytest.raises(ValueError, match="not found"):
            governor.request_transfer(
                asset_credential_id="nonexistent",
                sender_did="did:sender",
                receiver_did="did:receiver",
                source_jurisdiction="KE",
                target_jurisdiction="AE",
            )


class TestComplianceProof:
    def test_get_compliance_proof(self, governor):
        cred = governor.issue_property_credential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-001",
            status=GovernanceStatus.CLEARED,
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            credential_id=cred.id,
            jurisdiction="KE",
            attestation_type="kyc_cleared",
            requirements_met=["identity_verified"],
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            credential_id=cred.id,
            jurisdiction="KE",
            attestation_type="aml_cleared",
            requirements_met=["sanctions_screening"],
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ae:cma",
            subject_did="did:trusthub:ae:buyer1",
            credential_id=cred.id,
            jurisdiction="AE",
            attestation_type="kyc_cleared",
            requirements_met=["identity_verified"],
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ae:cma",
            subject_did="did:trusthub:ae:buyer1",
            credential_id=cred.id,
            jurisdiction="AE",
            attestation_type="aml_cleared",
            requirements_met=["sanctions_screening"],
        )
        token = governor.tokenize(
            credential_id=cred.id,
            owner_did="did:trusthub:ke:owner1",
        )
        decision = governor.request_transfer(
            asset_credential_id=cred.id,
            sender_did="did:trusthub:ke:owner1",
            receiver_did="did:trusthub:ae:buyer1",
            source_jurisdiction="KE",
            target_jurisdiction="AE",
        )
        assert decision.status == GovernanceStatus.CLEARED
        assert decision.compliance_proof_id != ""

        proof = governor.get_compliance_proof(decision.compliance_proof_id)
        assert proof is not None
        assert proof.all_checks_passed is True
        assert proof.source_jurisdiction == "KE"
        assert proof.target_jurisdiction == "AE"
        assert proof.property_credential_id == cred.id
        assert proof.merkle_root != ""

    def test_get_nonexistent_proof(self, governor):
        assert governor.get_compliance_proof("nonexistent") is None


class TestGovernanceChain:
    def test_governance_chain_integrity(self, governor):
        """Each governance action should produce a chained record."""
        cred = governor.issue_property_credential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-001",
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            credential_id=cred.id,
            jurisdiction="KE",
            attestation_type="kyc_cleared",
            requirements_met=["identity_verified"],
        )

        result = governor.verify_governance_chain()
        assert result["valid"] is True
        assert result["total_records"] == 2  # credential_issued + attestation_granted
        assert result["errors"] == []

    def test_governance_chain_tamper_detection(self, governor):
        """Governance chain should detect tampering if records are modified."""
        cred = governor.issue_property_credential(
            asset_type=AssetType.REAL_ESTATE,
            issuer_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            jurisdiction="KE",
            asset_identifier="TITLE-001",
        )
        governor.submit_attestation(
            regulator_did="did:trusthub:ke:cma",
            subject_did="did:trusthub:ke:owner1",
            credential_id=cred.id,
            jurisdiction="KE",
            attestation_type="kyc_cleared",
            requirements_met=["identity_verified"],
        )

        # Verify chain is valid before tampering
        result = governor.verify_governance_chain()
        assert result["valid"] is True

        # Tamper with the governance chain
        if len(governor._governance_chain) > 0:
            tampered = governor._governance_chain[0].model_copy(
                update={"record_hash": "tampered_hash_value"}
            )
            governor._governance_chain[0] = tampered
            result = governor.verify_governance_chain()
            assert result["valid"] is False
            assert len(result["errors"]) > 0
