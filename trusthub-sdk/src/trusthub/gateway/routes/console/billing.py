"""Console billing routes — API key management, usage, subscription status.

On the hosted gateway every route here acts only on the caller's own organization.
On a local gateway there is no sign-in and the organization comes from the request.
"""

from __future__ import annotations

import time
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, model_validator

from trusthub.billing.models import BillingTier, KeyScope, TIER_LIMITS, FREE_TRIAL_DAYS
from trusthub.gateway.routes.console.models import Identity

router = APIRouter(prefix="/console/billing", tags=["billing"])

LOCAL_ORG = "default"
SIGNUPS_PER_CLIENT_PER_HOUR = 5
SIGNUPS_PER_HOUR = 60
MAX_LISTED_KEYS = 1_000
MAX_FULL_KEYS = 20


# ── Access ──────────────────────────────────────────────────────────────────


def _org_for(request: Request, requested: str | None) -> str:
    """The org this call may act on. Asking for someone else's org is refused."""
    principal = getattr(request.state, "principal", None)
    if principal is None:
        return requested or LOCAL_ORG
    if principal.is_service:
        if not requested:
            raise HTTPException(status_code=400, detail="org_id is required")
        return requested
    if requested and requested != principal.org_id:
        raise HTTPException(status_code=403, detail="This key belongs to another organization.")
    return principal.org_id


def _require_service(request: Request) -> None:
    """Allow only the console server (or a local gateway, which has no sign-in)."""
    principal = getattr(request.state, "principal", None)
    if principal is not None and not principal.is_service:
        raise HTTPException(status_code=403, detail="Not available to API keys.")


# ── Request Models ──────────────────────────────────────────────────────────


class CreateKeyRequest(BaseModel):
    org_id: str | None = None
    name: str = Field(default="Default", max_length=64)
    start_trial: bool = False
    scope: KeyScope = KeyScope.FULL
    identity_did: Identity | None = None

    @model_validator(mode="after")
    def _agent_key_has_an_identity(self) -> CreateKeyRequest:
        if (self.scope == KeyScope.CHECK) != (self.identity_did is not None):
            raise ValueError("a check key, and only a check key, needs identity_did")
        return self


class SignupRequest(BaseModel):
    # Lowercase letters, digits and hyphens: the org id becomes part of a DID.
    org_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$")
    start_trial: bool = False
    client_id: str = Field(default="unknown", max_length=128)


class UpgradeTierRequest(BaseModel):
    org_id: str
    tier: BillingTier
    status: str = "active"
    stripe_subscription_id: str | None = None
    stripe_customer_id: str | None = None
    stripe_price_id: str | None = None
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None
    cancel_at_period_end: bool = False


# ── Sign-up and session ─────────────────────────────────────────────────────


def _check_signup_rate(request: Request, client_id: str) -> None:
    now = time.monotonic()
    recent: list[tuple[float, str]] = [
        entry
        for entry in getattr(request.app.state, "recent_signups", [])
        if now - entry[0] < 3600
    ]
    from_client = sum(1 for _, client in recent if client == client_id)
    if from_client >= SIGNUPS_PER_CLIENT_PER_HOUR or len(recent) >= SIGNUPS_PER_HOUR:
        raise HTTPException(status_code=429, detail="Too many sign-ups. Try again later.")
    recent.append((now, client_id))
    request.app.state.recent_signups = recent


@router.post("/signup")
async def sign_up(request: Request, body: SignupRequest):
    """Create a new organization and its first API key (called by the console server)."""
    _require_service(request)
    _check_signup_rate(request, body.client_id)
    key_mgr = request.app.state.key_manager
    if not key_mgr.claim_org(body.org_id):
        raise HTTPException(status_code=409, detail="That organization name is taken.")
    raw_key, key_record = key_mgr.create_key(
        org_id=body.org_id, name="First key", start_trial=body.start_trial
    )
    return {"api_key": raw_key, "org_id": body.org_id, "tier": key_record.tier.value}


@router.get("/session")
async def get_session(request: Request):
    """Describe the signed-in organization and its plan."""
    org_id = _org_for(request, None)
    key_mgr = request.app.state.key_manager
    tier = key_mgr.effective_tier(org_id)
    sub = key_mgr.get_subscription(org_id)
    trial_end = key_mgr.trial_ends_at(org_id)
    return {
        "org_id": org_id,
        "tier": tier.value,
        "subscription_status": sub["status"] if sub else None,
        "stripe_customer_id": sub.get("stripe_customer_id") if sub else None,
        "trial_available": key_mgr.trial_available(org_id),
        "trial_ends_at": trial_end.isoformat() if trial_end else None,
        "persistent_storage": getattr(request.app.state, "persistent_storage", False),
    }


# ── API Key Management ──────────────────────────────────────────────────────


@router.post("/keys")
async def create_api_key(request: Request, body: CreateKeyRequest):
    """Create a new API key for an organization."""
    key_mgr = request.app.state.key_manager
    org_id = _org_for(request, body.org_id)
    limit = MAX_FULL_KEYS
    if body.scope == KeyScope.CHECK:  # one for each identity
        limit = TIER_LIMITS[key_mgr.effective_tier(org_id)].max_dids
    if key_mgr.count_active_keys(org_id, body.scope) >= limit:
        raise HTTPException(
            status_code=409, detail=f"At most {limit} active keys of this kind. Revoke one first."
        )
    raw_key, key_record = key_mgr.create_key(
        org_id=org_id, name=body.name, start_trial=body.start_trial, scope=body.scope,
        identity_did=body.identity_did,
    )
    return {
        "api_key": raw_key,  # Only returned once!
        "key_id": key_record.key_id,
        "key_prefix": key_record.key_prefix,
        "org_id": key_record.org_id,
        "tier": key_record.tier.value,
        "name": key_record.name,
        "scope": key_record.scope.value,
        "identity_did": key_record.identity_did,
        "created_at": key_record.created_at.isoformat(),
        "trial_ends_at": key_record.trial_ends_at.isoformat() if key_record.trial_ends_at else None,
        "warning": "Store this API key securely — it cannot be retrieved again.",
    }


@router.get("/keys")
async def list_api_keys(request: Request, org_id: str | None = None):
    """List API keys for an organization (masked)."""
    key_mgr = request.app.state.key_manager
    keys = key_mgr.get_keys_for_org(_org_for(request, org_id), limit=MAX_LISTED_KEYS)
    return {
        "keys": [
            {
                "key_id": k.key_id,
                "key_prefix": k.key_prefix,
                "org_id": k.org_id,
                "tier": k.tier.value,
                "name": k.name,
                "scope": k.scope.value,
                "identity_did": k.identity_did,
                "created_at": k.created_at.isoformat(),
                "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
                "revoked": k.revoked,
                "trial_ends_at": k.trial_ends_at.isoformat() if k.trial_ends_at else None,
            }
            for k in keys
        ],
        "total": len(keys),
    }


@router.delete("/keys/{key_id}")
async def revoke_api_key(request: Request, key_id: str):
    """Revoke an API key."""
    key_mgr = request.app.state.key_manager
    if getattr(request.state, "principal", None) is not None:
        key = key_mgr.get_key(key_id)
        # Another org's key looks the same as one that does not exist.
        if key is None or key.org_id != _org_for(request, None):
            return {"status": "not_found", "message": "Key not found or already revoked"}
        if (
            key.scope == KeyScope.FULL
            and not key.revoked
            and key_mgr.count_active_keys(key.org_id, KeyScope.FULL) == 1
        ):
            raise HTTPException(
                status_code=409,
                detail="This is your only full key. Create another one before revoking it.",
            )
    success = key_mgr.revoke_key(key_id)
    if not success:
        return {"status": "not_found", "message": "Key not found or already revoked"}
    return {"status": "revoked", "key_id": key_id}


# ── Subscription Management ────────────────────────────────────────────────


@router.get("/subscription/{org_id}")
async def get_subscription(request: Request, org_id: str):
    """Get current subscription status for an organization."""
    org_id = _org_for(request, org_id)
    key_mgr = request.app.state.key_manager
    sub = key_mgr.get_subscription(org_id)
    tier = key_mgr.effective_tier(org_id)
    if not sub:
        return {
            "org_id": org_id,
            "tier": tier.value,
            "status": "active" if tier == BillingTier.FREE else "trialing",
            "limits": TIER_LIMITS[tier].model_dump(),
            "subscription": None,
        }
    return {
        "org_id": org_id,
        "tier": tier.value,
        "status": sub["status"],
        "limits": TIER_LIMITS[tier].model_dump(),
        "subscription": {
            "stripe_subscription_id": sub.get("stripe_subscription_id"),
            "stripe_customer_id": sub.get("stripe_customer_id"),
            "current_period_start": sub.get("current_period_start"),
            "current_period_end": sub.get("current_period_end"),
            "cancel_at_period_end": bool(sub.get("cancel_at_period_end")),
        },
    }


@router.post("/subscription")
async def update_subscription(request: Request, body: UpgradeTierRequest):
    """Store an organization's subscription (called by the console's Stripe webhook)."""
    _require_service(request)
    key_mgr = request.app.state.key_manager
    key_mgr.save_subscription(
        org_id=body.org_id,
        tier=body.tier,
        status=body.status,
        stripe_subscription_id=body.stripe_subscription_id,
        stripe_customer_id=body.stripe_customer_id,
        stripe_price_id=body.stripe_price_id,
        current_period_start=body.current_period_start,
        current_period_end=body.current_period_end,
        cancel_at_period_end=body.cancel_at_period_end,
    )
    tier = key_mgr.effective_tier(body.org_id)
    return {
        "status": "updated",
        "org_id": body.org_id,
        "tier": tier.value,
        "limits": TIER_LIMITS[tier].model_dump(),
    }


# ── Usage & Metering ───────────────────────────────────────────────────────


@router.get("/usage/{org_id}")
async def get_usage(request: Request, org_id: str, days: int = 30):
    """Get usage data for an organization."""
    org_id = _org_for(request, org_id)
    usage_meter = request.app.state.usage_meter
    records = usage_meter.get_usage_for_org(org_id, days=days)
    totals = usage_meter.get_org_totals(org_id)

    # Get current tier limits
    tier = request.app.state.key_manager.effective_tier(org_id)
    limits = TIER_LIMITS[tier]

    return {
        "org_id": org_id,
        "tier": tier.value,
        "limits": {
            "requests_per_day": limits.requests_per_day,
            "requests_per_minute": limits.requests_per_minute,
            "max_dids": limits.max_dids,
            "max_skills": limits.max_skills,
        },
        "totals": totals,
        "daily_usage": [
            {
                "date": r.date,
                "request_count": r.request_count,
                "dids_created": r.dids_created,
                "skills_registered": r.skills_registered,
            }
            for r in records
        ],
    }


# ── Pricing Info ────────────────────────────────────────────────────────────


@router.get("/pricing")
async def get_pricing(request: Request):
    """Get pricing tiers and their limits — used by marketing site and console."""
    return {
        "free_trial_days": FREE_TRIAL_DAYS,
        "tiers": {
            "free": {
                "name": "Community",
                "price": "$0",
                "price_monthly": 0,
                "description": "For individual developers",
                "limits": TIER_LIMITS[BillingTier.FREE].model_dump(),
            },
            "pro": {
                "name": "Pro",
                "price": "$99/mo",
                "price_monthly": 99,
                "description": "For teams building AI agent systems",
                "limits": TIER_LIMITS[BillingTier.PRO].model_dump(),
            },
            "enterprise": {
                "name": "Enterprise",
                "price": "Custom",
                "price_monthly": None,
                "description": "For organizations with advanced security and compliance needs",
                "limits": TIER_LIMITS[BillingTier.ENTERPRISE].model_dump(),
            },
        },
    }


@router.get("/stats")
async def get_billing_stats(request: Request):
    """Get billing overview stats."""
    _require_service(request)
    key_mgr = request.app.state.key_manager
    return key_mgr.get_stats()
