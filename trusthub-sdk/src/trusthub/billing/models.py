"""Billing models — tiers, API keys, subscriptions, usage records."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, Field
from uuid import uuid4


class BillingTier(str, Enum):
    """Trust Hub pricing tiers."""
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class TierLimits(BaseModel):
    """Rate limits and feature gates per tier."""
    requests_per_minute: int
    requests_per_day: int
    max_dids: int
    max_orgs: int
    max_skills: int
    federation_enabled: bool
    adr_enabled: bool
    aarts_enabled: bool
    beacon_enabled: bool
    audit_export_enabled: bool
    priority_support: bool


# Tier configuration
TIER_LIMITS: dict[BillingTier, TierLimits] = {
    BillingTier.FREE: TierLimits(
        requests_per_minute=30,
        requests_per_day=1_000,
        max_dids=25,
        max_orgs=1,
        max_skills=10,
        federation_enabled=False,
        adr_enabled=False,
        aarts_enabled=False,
        beacon_enabled=False,
        audit_export_enabled=False,
        priority_support=False,
    ),
    BillingTier.PRO: TierLimits(
        requests_per_minute=120,
        requests_per_day=50_000,
        max_dids=500,
        max_orgs=5,
        max_skills=100,
        federation_enabled=True,
        adr_enabled=True,
        aarts_enabled=True,
        beacon_enabled=True,
        audit_export_enabled=True,
        priority_support=False,
    ),
    BillingTier.ENTERPRISE: TierLimits(
        requests_per_minute=600,
        requests_per_day=500_000,
        max_dids=10_000,
        max_orgs=50,
        max_skills=1_000,
        federation_enabled=True,
        adr_enabled=True,
        aarts_enabled=True,
        beacon_enabled=True,
        audit_export_enabled=True,
        priority_support=True,
    ),
}


FREE_TRIAL_DAYS = 14

# Stripe statuses that keep a plan. "past_due" is the window in which Stripe is still
# retrying the card; once it gives up the status becomes "canceled" or "unpaid".
ENTITLED_STATUSES = frozenset({"active", "trialing", "past_due"})


class KeyScope(str, Enum):
    """What a key may do. Give agents a CHECK key: it cannot change rules or lift a quarantine.

    A RECORD key can only read the decision record, for a security system.
    """
    FULL = "full"
    CHECK = "check"
    RECORD = "record"


class APIKey(BaseModel):
    """An API key issued to a customer."""
    scope: KeyScope = KeyScope.FULL
    identity_did: str | None = None  # the only identity a CHECK key may speak for
    key_id: str = Field(default_factory=lambda: uuid4().hex[:16])
    key_hash: str = ""  # SHA-256 hash of the full key (th_live_xxx)
    key_prefix: str = ""  # First 8 chars for display (th_live_Ab12...)
    org_id: str
    tier: BillingTier = BillingTier.FREE
    name: str = "Default"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime | None = None
    revoked: bool = False
    revoked_at: datetime | None = None
    last_used_at: datetime | None = None
    # Stripe fields
    stripe_customer_id: str | None = None
    stripe_subscription_id: str | None = None
    # Trial
    trial_started_at: datetime | None = None
    trial_ends_at: datetime | None = None


class Subscription(BaseModel):
    """Maps a Stripe subscription to a Trust Hub org."""
    subscription_id: str = Field(default_factory=lambda: uuid4().hex)
    org_id: str
    tier: BillingTier
    status: str = "active"  # active, past_due, canceled, trialing
    stripe_subscription_id: str | None = None
    stripe_customer_id: str | None = None
    stripe_price_id: str | None = None
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None
    cancel_at_period_end: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UsageRecord(BaseModel):
    """Tracks API usage per key per day."""
    key_id: str
    org_id: str
    date: str  # YYYY-MM-DD
    request_count: int = 0
    dids_created: int = 0
    skills_registered: int = 0
    last_request_at: datetime | None = None
