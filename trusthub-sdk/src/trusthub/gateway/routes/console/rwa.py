"""Console RWA (Real-World Asset) tokenization governance API routes.

This is a PAID feature with a 14-day free trial.  Every endpoint verifies
the caller has an active RWA subscription (paid tier or within the trial
window) before proceeding.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from trusthub.billing.models import BillingTier, FREE_TRIAL_DAYS
from trusthub.rwa.models import (
    AssetType,
    ComplianceRule,
    GovernanceStatus,
    JurisdictionConfig,
)

router = APIRouter(prefix="/console/rwa", tags=["console-rwa"])


# ── Billing / Trial Access Gate ────────────────────────────────────────────


def _check_rwa_access(request: Request) -> dict:
    """Verify the caller has RWA access (paid subscription or active trial).

    Logic:
    1. Paid Pro/Enterprise subscription -> allow immediately.
    2. Existing trial within 14-day window -> allow.
    3. No trial yet -> start one automatically (first call) -> allow.
    4. Expired trial with no paid subscription -> HTTP 402.

    Returns a dict with access details so endpoints can include it if needed.
    """
    rwa_trial: dict[str, datetime] = request.app.state.rwa_trial

    # Determine caller identity — prefer org_id from header, fall back to default
    org_id = request.headers.get("x-org-id", "default")

    # Check for paid subscription via the billing key manager
    key_mgr = getattr(request.app.state, "key_manager", None)
    tier = BillingTier.FREE
    if key_mgr is not None:
        sub = key_mgr.get_subscription(org_id)
        if sub:
            tier = BillingTier(sub["tier"])

    if tier in (BillingTier.PRO, BillingTier.ENTERPRISE):
        return {"access": "paid", "trial_days_remaining": None, "tier": tier.value}

    # Trial path
    now = datetime.now(timezone.utc)

    if org_id not in rwa_trial:
        # First ever RWA call — start trial automatically
        rwa_trial[org_id] = now
        return {
            "access": "trial",
            "trial_days_remaining": FREE_TRIAL_DAYS,
            "tier": tier.value,
        }

    trial_started = rwa_trial[org_id]
    trial_end = trial_started + timedelta(days=FREE_TRIAL_DAYS)
    remaining = (trial_end - now).days

    if remaining >= 0:
        return {
            "access": "trial",
            "trial_days_remaining": remaining,
            "tier": tier.value,
        }

    # Trial expired, no paid subscription
    raise HTTPException(
        status_code=402,
        detail="RWA trial expired. Upgrade to Pro or Enterprise.",
    )


def _require_rwa(request: Request) -> dict:
    """Convenience wrapper — also checks that the RWA governor is initialised."""
    governor = getattr(request.app.state, "rwa_governor", None)
    if governor is None:
        raise HTTPException(status_code=503, detail="RWA module is not enabled")
    return _check_rwa_access(request)


# ── Request Models ─────────────────────────────────────────────────────────


class RegisterJurisdictionRequest(BaseModel):
    jurisdiction_code: str
    name: str
    regulatory_body: str
    regulatory_body_did: str
    recognized_asset_types: list[str] = Field(default_factory=list)
    required_credentials: list[str] = Field(default_factory=list)
    aml_framework: str = ""


class EstablishTrustRequest(BaseModel):
    source_jurisdiction: str
    target_jurisdiction: str
    trust_level: str = "mutual"  # "mutual", "one-way", "provisional"
    recognized_credentials: list[str] = Field(default_factory=list)


class IssueCredentialRequest(BaseModel):
    issuer_did: str
    subject_did: str
    asset_type: str
    jurisdiction: str
    asset_identifier: str
    asset_description: str = ""
    valuation: float | None = None
    valuation_currency: str = "USD"


class SubmitAttestationRequest(BaseModel):
    regulator_did: str
    subject_did: str
    credential_id: str
    jurisdiction: str
    attestation_type: str = "regulatory_approved"
    requirements_met: list[str] = Field(default_factory=list)


class TokenizeRequest(BaseModel):
    owner_did: str
    credential_id: str
    token_standard: str = "ERC-3643"
    chain_id: str = ""
    contract_address: str = ""


class TransferRequestBody(BaseModel):
    asset_credential_id: str
    sender_did: str
    receiver_did: str
    source_jurisdiction: str
    target_jurisdiction: str


class AddComplianceRuleRequest(BaseModel):
    jurisdiction: str
    rule_type: str
    description: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)


class ComplianceCheckRequest(BaseModel):
    credential_id: str
    source_jurisdiction: str
    target_jurisdiction: str


# ── Subscription Status ────────────────────────────────────────────────────


@router.get("/subscription")
async def rwa_subscription_status(request: Request):
    """Get RWA subscription status (trial days remaining, tier, etc.)."""
    access_info = _require_rwa(request)
    org_id = request.headers.get("x-org-id", "default")
    rwa_trial: dict[str, datetime] = request.app.state.rwa_trial
    trial_started = rwa_trial.get(org_id)
    return {
        "org_id": org_id,
        "access": access_info["access"],
        "tier": access_info["tier"],
        "trial_days_remaining": access_info["trial_days_remaining"],
        "trial_started_at": trial_started.isoformat() if trial_started else None,
    }


# ── Jurisdiction Management ───────────────────────────────────────────────


@router.get("/jurisdictions")
async def list_jurisdictions(request: Request):
    """List registered jurisdictions."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor
    jurisdictions = governor.registry.list_all()
    return {
        "jurisdictions": [j.model_dump(mode="json") for j in jurisdictions],
        "total": len(jurisdictions),
    }


@router.post("/jurisdictions")
async def register_jurisdiction(request: Request, body: RegisterJurisdictionRequest):
    """Register a new jurisdiction for RWA governance."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    asset_types = [AssetType(t) for t in body.recognized_asset_types]
    config = JurisdictionConfig(
        jurisdiction_code=body.jurisdiction_code,
        name=body.name,
        regulatory_body=body.regulatory_body,
        regulatory_body_did=body.regulatory_body_did,
        recognized_asset_types=asset_types,
        required_credentials=body.required_credentials,
        aml_framework=body.aml_framework,
    )
    governor.registry.register(config)

    governor._append_governance_record(
        record_type="jurisdiction_registered",
        actor_did=body.regulatory_body_did,
        subject_id=body.jurisdiction_code,
        jurisdiction=body.jurisdiction_code,
        payload=config.model_dump(mode="json"),
    )

    return config.model_dump(mode="json")


@router.get("/jurisdictions/{code}")
async def get_jurisdiction(request: Request, code: str):
    """Get a jurisdiction by code."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor
    jurisdiction = governor.registry.get(code)
    if not jurisdiction:
        raise HTTPException(status_code=404, detail="Jurisdiction not found")
    return jurisdiction.model_dump(mode="json")


@router.post("/jurisdictions/trust")
async def establish_trust(request: Request, body: EstablishTrustRequest):
    """Establish trust between two jurisdictions."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    # Verify both jurisdictions exist
    source = governor.registry.get(body.source_jurisdiction)
    target = governor.registry.get(body.target_jurisdiction)
    if not source:
        raise HTTPException(
            status_code=404,
            detail=f"Source jurisdiction '{body.source_jurisdiction}' not found",
        )
    if not target:
        raise HTTPException(
            status_code=404,
            detail=f"Target jurisdiction '{body.target_jurisdiction}' not found",
        )

    try:
        trust_record = governor.registry.establish_trust(
            source=body.source_jurisdiction,
            target=body.target_jurisdiction,
            trust_level=body.trust_level,
            recognized_credentials=body.recognized_credentials,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    governor._append_governance_record(
        record_type="trust_established",
        actor_did=source.regulatory_body_did,
        subject_id=f"{body.source_jurisdiction}->{body.target_jurisdiction}",
        jurisdiction=body.source_jurisdiction,
        payload=trust_record,
    )

    return trust_record


# ── Property Credentials ──────────────────────────────────────────────────


@router.get("/credentials")
async def list_credentials(
    request: Request,
    jurisdiction: str | None = None,
    subject_did: str | None = None,
    limit: int = 50,
):
    """List property credentials."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor
    credentials = governor.store.list_credentials(
        jurisdiction=jurisdiction, subject_did=subject_did,
    )
    credentials = credentials[:limit]
    return {
        "credentials": [c.model_dump(mode="json") for c in credentials],
        "total": len(credentials),
    }


@router.post("/credentials")
async def issue_credential(request: Request, body: IssueCredentialRequest):
    """Issue a property credential for a real-world asset."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    try:
        credential = governor.issue_property_credential(
            issuer_did=body.issuer_did,
            subject_did=body.subject_did,
            asset_type=AssetType(body.asset_type),
            jurisdiction=body.jurisdiction,
            asset_identifier=body.asset_identifier,
            asset_description=body.asset_description,
            valuation=body.valuation,
            valuation_currency=body.valuation_currency,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return credential.model_dump(mode="json")


@router.get("/credentials/{credential_id}")
async def get_credential(request: Request, credential_id: str):
    """Get a property credential by ID."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor
    credential = governor.store.get_credential(credential_id)
    if not credential:
        raise HTTPException(status_code=404, detail="Credential not found")
    return credential.model_dump(mode="json")


# ── Regulatory Attestations ───────────────────────────────────────────────


@router.get("/attestations")
async def list_attestations(
    request: Request,
    jurisdiction: str | None = None,
    subject_did: str | None = None,
    limit: int = 50,
):
    """List regulatory attestations."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor
    attestations = governor.store.list_attestations(
        jurisdiction=jurisdiction, subject_did=subject_did,
    )
    attestations = attestations[:limit]
    return {
        "attestations": [a.model_dump(mode="json") for a in attestations],
        "total": len(attestations),
    }


@router.post("/attestations")
async def submit_attestation(request: Request, body: SubmitAttestationRequest):
    """Submit a regulatory attestation for a credential."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    try:
        attestation = governor.submit_attestation(
            regulator_did=body.regulator_did,
            subject_did=body.subject_did,
            credential_id=body.credential_id,
            jurisdiction=body.jurisdiction,
            attestation_type=body.attestation_type,
            requirements_met=body.requirements_met,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return attestation.model_dump(mode="json")


@router.get("/attestations/{attestation_id}")
async def get_attestation(request: Request, attestation_id: str):
    """Get an attestation by ID."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor
    attestation = governor.store.get_attestation(attestation_id)
    if not attestation:
        raise HTTPException(status_code=404, detail="Attestation not found")
    return attestation.model_dump(mode="json")


# ── Tokenization ──────────────────────────────────────────────────────────


@router.post("/tokens")
async def tokenize_asset(request: Request, body: TokenizeRequest):
    """Tokenize a real-world asset backed by a verified credential."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    try:
        token = governor.tokenize(
            owner_did=body.owner_did,
            credential_id=body.credential_id,
            token_standard=body.token_standard,
            chain_id=body.chain_id,
            contract_address=body.contract_address,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return token.model_dump(mode="json")


@router.get("/tokens")
async def list_tokens(
    request: Request,
    owner_did: str | None = None,
    jurisdiction: str | None = None,
    limit: int = 50,
):
    """List tokenized assets."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor
    tokens = governor.store.list_tokens(
        owner_did=owner_did, jurisdiction=jurisdiction,
    )
    tokens = tokens[:limit]
    return {
        "tokens": [t.model_dump(mode="json") for t in tokens],
        "total": len(tokens),
    }


@router.get("/tokens/{token_id}")
async def get_token(request: Request, token_id: str):
    """Get a tokenized asset by ID."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor
    token = governor.store.get_token(token_id)
    if not token:
        raise HTTPException(status_code=404, detail="Token not found")
    return token.model_dump(mode="json")


# ── Cross-Border Transfers ────────────────────────────────────────────────


@router.post("/transfers")
async def request_transfer(request: Request, body: TransferRequestBody):
    """Request a cross-border asset transfer with governance evaluation."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    try:
        decision = governor.request_transfer(
            asset_credential_id=body.asset_credential_id,
            sender_did=body.sender_did,
            receiver_did=body.receiver_did,
            source_jurisdiction=body.source_jurisdiction,
            target_jurisdiction=body.target_jurisdiction,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    result: dict[str, Any] = {"decision": decision.model_dump(mode="json")}

    # Include compliance proof if the transfer was approved
    if decision.compliance_proof_id:
        proof = governor.get_compliance_proof(decision.compliance_proof_id)
        if proof:
            result["compliance_proof"] = proof.model_dump(mode="json")

    return result


@router.get("/transfers/{transfer_id}")
async def get_transfer(request: Request, transfer_id: str):
    """Get transfer status and decision."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    transfer = governor.store.get_transfer(transfer_id)
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer not found")

    result: dict[str, Any] = {"transfer": transfer.model_dump(mode="json")}

    # Look for associated compliance proof
    proofs = governor.store.list_compliance_proofs(transfer_id=transfer_id)
    if proofs:
        result["compliance_proof"] = proofs[0].model_dump(mode="json")

    return result


@router.get("/transfers/{transfer_id}/proof")
async def get_transfer_proof(request: Request, transfer_id: str):
    """Get compliance proof for a transfer."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    transfer = governor.store.get_transfer(transfer_id)
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer not found")

    proofs = governor.store.list_compliance_proofs(transfer_id=transfer_id)
    if not proofs:
        raise HTTPException(
            status_code=404,
            detail="No compliance proof found for this transfer",
        )
    return proofs[0].model_dump(mode="json")


# ── Compliance Rules ──────────────────────────────────────────────────────


@router.post("/compliance/rules")
async def add_compliance_rule(request: Request, body: AddComplianceRuleRequest):
    """Add a compliance rule for a jurisdiction."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    # Verify jurisdiction exists
    jurisdiction = governor.registry.get(body.jurisdiction)
    if not jurisdiction:
        raise HTTPException(
            status_code=404,
            detail=f"Jurisdiction '{body.jurisdiction}' not found",
        )

    rule = ComplianceRule(
        jurisdiction=body.jurisdiction,
        rule_type=body.rule_type,
        description=body.description,
        parameters=body.parameters,
    )
    governor.compliance.add_rule(body.jurisdiction, rule)

    governor._append_governance_record(
        record_type="compliance_rule_added",
        actor_did=jurisdiction.regulatory_body_did,
        subject_id=rule.id,
        jurisdiction=body.jurisdiction,
        payload=rule.model_dump(mode="json"),
    )

    return rule.model_dump(mode="json")


@router.get("/compliance/rules")
async def list_compliance_rules(
    request: Request,
    jurisdiction: str | None = None,
    limit: int = 50,
):
    """List compliance rules."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    # Access the compliance engine's internal rules storage
    all_rules: list[ComplianceRule] = []
    if jurisdiction is not None:
        all_rules = governor.compliance._rules.get(jurisdiction, [])
    else:
        for rules in governor.compliance._rules.values():
            all_rules.extend(rules)

    all_rules = all_rules[:limit]
    return {
        "rules": [r.model_dump(mode="json") for r in all_rules],
        "total": len(all_rules),
    }


@router.post("/compliance/check")
async def compliance_check(request: Request, body: ComplianceCheckRequest):
    """Run a dry-run compliance check for a cross-border transfer."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    credential = governor.store.get_credential(body.credential_id)
    if not credential:
        raise HTTPException(status_code=404, detail="Credential not found")

    source_j = governor.registry.get(body.source_jurisdiction)
    target_j = governor.registry.get(body.target_jurisdiction)
    if not source_j:
        raise HTTPException(
            status_code=404,
            detail=f"Source jurisdiction '{body.source_jurisdiction}' not found",
        )
    if not target_j:
        raise HTTPException(
            status_code=404,
            detail=f"Target jurisdiction '{body.target_jurisdiction}' not found",
        )

    # Run the compliance engine's credential evaluation for each jurisdiction
    source_checks = governor.compliance.evaluate_credential(credential)
    target_checks = governor.compliance.evaluate_credential(credential)

    # Also check attestations via a simulated transfer evaluation
    attestations = governor.store.get_attestations_for_credential(body.credential_id)
    from trusthub.rwa.models import TransferRequest as RWATransferRequest

    dry_run_transfer = RWATransferRequest(
        asset_credential_id=body.credential_id,
        sender_did=credential.subject_did,
        receiver_did="dry-run",
        source_jurisdiction=body.source_jurisdiction,
        target_jurisdiction=body.target_jurisdiction,
    )
    decision = governor.compliance.evaluate_transfer(
        dry_run_transfer, credential, attestations,
    )

    all_passed = decision.status == GovernanceStatus.CLEARED

    return {
        "credential_id": body.credential_id,
        "source_jurisdiction": body.source_jurisdiction,
        "target_jurisdiction": body.target_jurisdiction,
        "source_checks": decision.source_checks,
        "target_checks": decision.target_checks,
        "federation_verified": decision.federation_verified,
        "all_checks_passed": all_passed,
        "reasons": decision.reasons,
        "dry_run": True,
    }


# ── Governance Chain ──────────────────────────────────────────────────────


@router.get("/governance/records")
async def list_governance_records(
    request: Request,
    jurisdiction: str | None = None,
    record_type: str | None = None,
    limit: int = 50,
):
    """List governance audit records."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor

    records = list(governor._governance_chain)
    if jurisdiction is not None:
        records = [r for r in records if r.jurisdiction == jurisdiction]
    if record_type is not None:
        records = [r for r in records if r.record_type == record_type]
    records = records[:limit]

    return {
        "records": [r.model_dump(mode="json") for r in records],
        "total": len(records),
    }


@router.get("/governance/verify")
async def verify_governance_chain(request: Request):
    """Verify the integrity of the governance audit chain."""
    _require_rwa(request)
    governor = request.app.state.rwa_governor
    return governor.verify_governance_chain()
