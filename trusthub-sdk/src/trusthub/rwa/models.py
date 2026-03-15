"""RWA tokenization governance models — asset credentials, attestations, and compliance proofs."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AssetType(str, Enum):
    """Classification of real-world asset types."""

    REAL_ESTATE = "real_estate"
    SECURITIES = "securities"
    COMMODITIES = "commodities"
    INFRASTRUCTURE = "infrastructure"
    INTELLECTUAL_PROPERTY = "intellectual_property"
    PRIVATE_EQUITY = "private_equity"
    DEBT_INSTRUMENTS = "debt_instruments"


class GovernanceStatus(str, Enum):
    """Status of a governance evaluation or credential."""

    PENDING = "pending"
    CLEARED = "cleared"
    REJECTED = "rejected"
    SUSPENDED = "suspended"
    EXPIRED = "expired"


class ComplianceRule(BaseModel):
    """A single compliance rule applied within a jurisdiction."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    jurisdiction: str
    rule_type: str  # "kyc_required", "aml_required", "valuation_cap", "asset_type_restriction", "credential_required"
    description: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)  # rule-specific params
    active: bool = True


class JurisdictionConfig(BaseModel):
    """Represents a recognized jurisdiction and its regulatory framework."""

    model_config = ConfigDict(frozen=True)

    jurisdiction_code: str  # ISO 3166-1 alpha-2 (KE, AE, SG, GB, US)
    name: str
    regulatory_body: str  # e.g. "Kenya Capital Markets Authority"
    regulatory_body_did: str  # DID of the regulatory body
    recognized_asset_types: list[AssetType] = Field(default_factory=list)
    required_credentials: list[str] = Field(default_factory=list)  # credential types required
    aml_framework: str = ""  # e.g. "FATF", "EU AMLD6"
    active: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


class PropertyCredential(BaseModel):
    """A verifiable credential attesting property/asset ownership."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    asset_type: AssetType
    issuer_did: str  # DID of the issuing registry/authority
    subject_did: str  # DID of the asset owner
    jurisdiction: str  # jurisdiction_code
    asset_identifier: str  # title deed number, ISIN, etc.
    asset_description: str = ""
    valuation: float | None = None
    valuation_currency: str = "USD"
    issued_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None
    credential_hash: str = ""  # SHA3-256 hash of the credential content
    signature: str = ""  # PQC signature from issuer
    status: GovernanceStatus = GovernanceStatus.PENDING
    metadata: dict[str, Any] = Field(default_factory=dict)


class RegulatoryAttestation(BaseModel):
    """Attestation from a regulatory body that compliance requirements are met."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    regulator_did: str
    subject_did: str  # who is being attested
    asset_credential_id: str  # links to PropertyCredential
    jurisdiction: str
    attestation_type: str  # "kyc_cleared", "aml_cleared", "regulatory_approved"
    requirements_met: list[str] = Field(default_factory=list)
    issued_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None
    signature: str = ""
    status: GovernanceStatus = GovernanceStatus.CLEARED
    metadata: dict[str, Any] = Field(default_factory=dict)


class ComplianceProof(BaseModel):
    """Merkle-provable proof that all governance checks passed for a transfer."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    transfer_id: str
    source_jurisdiction: str
    target_jurisdiction: str
    property_credential_id: str
    attestation_ids: list[str] = Field(default_factory=list)
    policy_decisions: list[dict[str, Any]] = Field(default_factory=list)
    merkle_root: str = ""
    merkle_proof: list[str] = Field(default_factory=list)
    all_checks_passed: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    signature: str = ""  # PQC signed by the governance engine


class TransferRequest(BaseModel):
    """Request to transfer a tokenized asset across jurisdictions."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    asset_credential_id: str
    sender_did: str
    receiver_did: str
    source_jurisdiction: str
    target_jurisdiction: str
    requested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)


class TransferDecision(BaseModel):
    """Result of governance evaluation for a cross-border transfer."""

    model_config = ConfigDict(frozen=True)

    transfer_id: str
    status: GovernanceStatus
    compliance_proof_id: str = ""
    source_checks: list[dict[str, Any]] = Field(default_factory=list)
    target_checks: list[dict[str, Any]] = Field(default_factory=list)
    federation_verified: bool = False
    reasons: list[str] = Field(default_factory=list)
    decided_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class GovernanceRecord(BaseModel):
    """An immutable record in the governance audit chain."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    record_type: str  # "credential_issued", "attestation_granted", "transfer_evaluated", "transfer_completed", "transfer_rejected"
    actor_did: str
    subject_id: str  # credential/attestation/transfer ID
    jurisdiction: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    previous_hash: str = ""
    record_hash: str = ""
    signature: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RWAToken(BaseModel):
    """Represents a tokenized real-world asset with full governance chain."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    asset_type: AssetType
    owner_did: str
    property_credential_id: str
    jurisdiction: str
    token_standard: str = ""  # "ERC-3643", "ERC-1400", etc.
    chain_id: str = ""  # blockchain network
    contract_address: str = ""
    attestation_ids: list[str] = Field(default_factory=list)
    governance_status: GovernanceStatus = GovernanceStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)
