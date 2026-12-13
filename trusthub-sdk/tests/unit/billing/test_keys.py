"""Tests for plan, trial and API key logic."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from trusthub.billing.keys import APIKeyManager
from trusthub.billing.models import BillingTier


@pytest.fixture
def mgr(tmp_path):
    return APIKeyManager(path=tmp_path / "billing.db")


def _end_trial(mgr: APIKeyManager, org: str) -> None:
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    mgr._conn.execute("UPDATE api_keys SET trial_ends_at = ? WHERE org_id = ?", (past, org))


def test_new_org_is_on_the_free_plan(mgr):
    _, key = mgr.create_key("acme")
    assert key.tier == BillingTier.FREE


def test_trial_grants_pro_then_ends(mgr):
    raw, key = mgr.create_key("acme", start_trial=True)
    assert key.tier == BillingTier.PRO
    _end_trial(mgr, "acme")
    assert mgr.validate_key(raw).tier == BillingTier.FREE


def test_an_org_gets_one_trial(mgr):
    mgr.create_key("acme", start_trial=True)
    _end_trial(mgr, "acme")
    _, second = mgr.create_key("acme", start_trial=True)
    assert second.trial_ends_at is None
    assert second.tier == BillingTier.FREE


def test_key_created_after_payment_gets_the_paid_plan(mgr):
    mgr.save_subscription("acme", BillingTier.PRO, stripe_subscription_id="sub_1")
    raw, key = mgr.create_key("acme")
    assert key.tier == BillingTier.PRO
    assert mgr.validate_key(raw).tier == BillingTier.PRO


@pytest.mark.parametrize(
    ("status", "tier"),
    [
        ("active", BillingTier.PRO),
        ("trialing", BillingTier.PRO),
        ("past_due", BillingTier.PRO),
        ("canceled", BillingTier.FREE),
        ("unpaid", BillingTier.FREE),
        ("incomplete", BillingTier.FREE),
        ("incomplete_expired", BillingTier.FREE),
        ("paused", BillingTier.FREE),
    ],
)
def test_status_decides_the_plan(mgr, status, tier):
    raw, _ = mgr.create_key("acme")
    mgr.save_subscription("acme", BillingTier.PRO, status=status, stripe_subscription_id="sub_1")
    assert mgr.effective_tier("acme") == tier
    assert mgr.validate_key(raw).tier == tier


def test_repeated_delivery_keeps_one_subscription(mgr):
    for _ in range(3):
        mgr.save_subscription("acme", BillingTier.PRO, stripe_subscription_id="sub_1")
    count = mgr._conn.execute("SELECT COUNT(*) FROM subscriptions").fetchone()[0]
    assert count == 1


def test_canceling_an_old_subscription_keeps_the_new_one(mgr):
    mgr.save_subscription("acme", BillingTier.PRO, stripe_subscription_id="sub_new")
    mgr.save_subscription(
        "acme", BillingTier.PRO, status="canceled", stripe_subscription_id="sub_old"
    )
    assert mgr.effective_tier("acme") == BillingTier.PRO
    assert mgr.get_subscription("acme")["stripe_subscription_id"] == "sub_new"


def test_explicit_move_to_free_ends_the_plan(mgr):
    mgr.save_subscription("acme", BillingTier.PRO, stripe_subscription_id="sub_1")
    mgr.save_subscription("acme", BillingTier.FREE)
    assert mgr.effective_tier("acme") == BillingTier.FREE


def test_paid_org_cannot_start_a_trial_later(mgr):
    mgr.save_subscription(
        "acme", BillingTier.PRO, status="canceled", stripe_subscription_id="sub_1"
    )
    assert not mgr.trial_available("acme")


def test_org_name_can_be_claimed_once(mgr):
    assert mgr.claim_org("acme")
    assert not mgr.claim_org("acme")
    mgr.create_key("existing")
    assert not mgr.claim_org("existing")


def test_keys_and_plans_survive_a_restart(tmp_path):
    first = APIKeyManager(path=tmp_path / "b.db")
    raw, _ = first.create_key("acme")
    first.save_subscription("acme", BillingTier.PRO, stripe_subscription_id="sub_1")
    first._conn.close()
    assert APIKeyManager(path=tmp_path / "b.db").validate_key(raw).tier == BillingTier.PRO
