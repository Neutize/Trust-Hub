"""Console billing routes — API key management, usage, subscription status."""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from trusthub.billing.models import BillingTier, TIER_LIMITS, FREE_TRIAL_DAYS

router = APIRouter(prefix="/console/billing", tags=["billing"])


# ── Request Models ──────────────────────────────────────────────────────────


class CreateKeyRequest(BaseModel):
    org_id: str
    name: str = "Default"
    start_trial: bool = False


class UpgradeTierRequest(BaseModel):
    org_id: str
    tier: str  # "pro" or "enterprise"
    stripe_subscription_id: str | None = None
    stripe_customer_id: str | None = None
    stripe_price_id: str | None = None


# ── API Key Management ──────────────────────────────────────────────────────


@router.post("/keys")
async def create_api_key(request: Request, body: CreateKeyRequest):
    """Create a new API key for an organization."""
    key_mgr = request.app.state.key_manager
    raw_key, key_record = key_mgr.create_key(
        org_id=body.org_id,
        name=body.name,
        start_trial=body.start_trial,
    )
    return {
        "api_key": raw_key,  # Only returned once!
        "key_id": key_record.key_id,
        "key_prefix": key_record.key_prefix,
        "org_id": key_record.org_id,
        "tier": key_record.tier.value,
        "name": key_record.name,
        "created_at": key_record.created_at.isoformat(),
        "trial_ends_at": key_record.trial_ends_at.isoformat() if key_record.trial_ends_at else None,
        "warning": "Store this API key securely — it cannot be retrieved again.",
    }


@router.get("/keys")
async def list_api_keys(request: Request, org_id: str):
    """List API keys for an organization (masked)."""
    key_mgr = request.app.state.key_manager
    keys = key_mgr.get_keys_for_org(org_id)
    return {
        "keys": [
            {
                "key_id": k.key_id,
                "key_prefix": k.key_prefix,
                "org_id": k.org_id,
                "tier": k.tier.value,
                "name": k.name,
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
    success = key_mgr.revoke_key(key_id)
    if not success:
        return {"status": "not_found", "message": "Key not found or already revoked"}
    return {"status": "revoked", "key_id": key_id}


# ── Subscription Management ────────────────────────────────────────────────


@router.get("/subscription/{org_id}")
async def get_subscription(request: Request, org_id: str):
    """Get current subscription status for an organization."""
    key_mgr = request.app.state.key_manager
    sub = key_mgr.get_subscription(org_id)
    if not sub:
        return {
            "org_id": org_id,
            "tier": "free",
            "status": "active",
            "limits": TIER_LIMITS[BillingTier.FREE].model_dump(),
            "subscription": None,
        }
    tier = BillingTier(sub["tier"])
    return {
        "org_id": org_id,
        "tier": sub["tier"],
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
    """Update an organization's subscription tier (called by Stripe webhook handler)."""
    key_mgr = request.app.state.key_manager
    tier = BillingTier(body.tier)
    key_mgr.save_subscription(
        org_id=body.org_id,
        tier=tier,
        stripe_subscription_id=body.stripe_subscription_id,
        stripe_customer_id=body.stripe_customer_id,
        stripe_price_id=body.stripe_price_id,
    )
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
    usage_meter = request.app.state.usage_meter
    records = usage_meter.get_usage_for_org(org_id, days=days)
    totals = usage_meter.get_org_totals(org_id)

    # Get current tier limits
    key_mgr = request.app.state.key_manager
    sub = key_mgr.get_subscription(org_id)
    tier = BillingTier(sub["tier"]) if sub else BillingTier.FREE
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
                "description": "For individual developers and open-source projects",
                "limits": TIER_LIMITS[BillingTier.FREE].model_dump(),
            },
            "pro": {
                "name": "Pro",
                "price": "$99/mo",
                "price_monthly": 99,
                "description": "For teams building production AI agent systems",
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
    key_mgr = request.app.state.key_manager
    return key_mgr.get_stats()
