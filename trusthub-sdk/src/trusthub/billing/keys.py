"""API key generation, storage, and validation."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

from trusthub.billing.models import (
    APIKey,
    BillingTier,
    FREE_TRIAL_DAYS,
    TIER_LIMITS,
)


class APIKeyManager:
    """Manages API keys with SQLite-backed storage."""

    def __init__(self, path: Path | str | None = None):
        db_path = str(path) if path else ":memory:"
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS api_keys (
                key_id TEXT PRIMARY KEY,
                key_hash TEXT NOT NULL UNIQUE,
                key_prefix TEXT NOT NULL,
                org_id TEXT NOT NULL,
                tier TEXT NOT NULL DEFAULT 'free',
                name TEXT NOT NULL DEFAULT 'Default',
                created_at TEXT NOT NULL,
                expires_at TEXT,
                revoked INTEGER NOT NULL DEFAULT 0,
                revoked_at TEXT,
                last_used_at TEXT,
                stripe_customer_id TEXT,
                stripe_subscription_id TEXT,
                trial_started_at TEXT,
                trial_ends_at TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_api_keys_org ON api_keys(org_id);
            CREATE INDEX IF NOT EXISTS idx_api_keys_hash ON api_keys(key_hash);

            CREATE TABLE IF NOT EXISTS subscriptions (
                subscription_id TEXT PRIMARY KEY,
                org_id TEXT NOT NULL,
                tier TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                stripe_subscription_id TEXT UNIQUE,
                stripe_customer_id TEXT,
                stripe_price_id TEXT,
                current_period_start TEXT,
                current_period_end TEXT,
                cancel_at_period_end INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_subs_org ON subscriptions(org_id);
        """)
        self._conn.commit()

    # ── Key Generation ──────────────────────────────────────────────────

    def create_key(
        self,
        org_id: str,
        tier: BillingTier = BillingTier.FREE,
        name: str = "Default",
        start_trial: bool = False,
    ) -> tuple[str, APIKey]:
        """Generate a new API key. Returns (raw_key, api_key_record).

        The raw key is only returned once — store it securely.
        Format: th_live_{32 random chars}
        """
        raw_secret = secrets.token_urlsafe(32)
        raw_key = f"th_live_{raw_secret}"
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        key_prefix = f"th_live_{raw_secret[:8]}..."

        now = datetime.now(timezone.utc)
        trial_started = now if start_trial else None
        trial_ends = (now + timedelta(days=FREE_TRIAL_DAYS)) if start_trial else None

        key = APIKey(
            key_hash=key_hash,
            key_prefix=key_prefix,
            org_id=org_id,
            tier=tier,
            name=name,
            created_at=now,
            trial_started_at=trial_started,
            trial_ends_at=trial_ends,
        )

        self._conn.execute(
            """INSERT INTO api_keys
               (key_id, key_hash, key_prefix, org_id, tier, name, created_at,
                trial_started_at, trial_ends_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (key.key_id, key_hash, key_prefix, org_id, tier.value, name,
             now.isoformat(),
             trial_started.isoformat() if trial_started else None,
             trial_ends.isoformat() if trial_ends else None),
        )
        self._conn.commit()
        return raw_key, key

    # ── Key Validation ──────────────────────────────────────────────────

    def validate_key(self, raw_key: str) -> APIKey | None:
        """Validate an API key and return its record, or None if invalid."""
        if not raw_key or not raw_key.startswith("th_live_"):
            return None

        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        row = self._conn.execute(
            "SELECT * FROM api_keys WHERE key_hash = ?", (key_hash,)
        ).fetchone()

        if not row:
            return None

        key = self._row_to_key(row)

        if key.revoked:
            return None

        if key.expires_at and key.expires_at < datetime.now(timezone.utc):
            return None

        # Check trial expiration — downgrade to FREE if trial ended
        if key.trial_ends_at and key.trial_ends_at < datetime.now(timezone.utc):
            if key.tier != BillingTier.FREE:
                # Check if they have an active subscription
                sub = self.get_subscription(key.org_id)
                if not sub or sub.get("status") != "active":
                    self._conn.execute(
                        "UPDATE api_keys SET tier = ? WHERE key_id = ?",
                        (BillingTier.FREE.value, key.key_id),
                    )
                    self._conn.commit()
                    key.tier = BillingTier.FREE

        # Update last_used_at
        now = datetime.now(timezone.utc)
        self._conn.execute(
            "UPDATE api_keys SET last_used_at = ? WHERE key_id = ?",
            (now.isoformat(), key.key_id),
        )
        self._conn.commit()
        key.last_used_at = now

        return key

    # ── Key Management ──────────────────────────────────────────────────

    def get_key(self, key_id: str) -> APIKey | None:
        row = self._conn.execute(
            "SELECT * FROM api_keys WHERE key_id = ?", (key_id,)
        ).fetchone()
        return self._row_to_key(row) if row else None

    def get_keys_for_org(self, org_id: str) -> list[APIKey]:
        rows = self._conn.execute(
            "SELECT * FROM api_keys WHERE org_id = ? ORDER BY created_at DESC",
            (org_id,),
        ).fetchall()
        return [self._row_to_key(r) for r in rows]

    def revoke_key(self, key_id: str) -> bool:
        now = datetime.now(timezone.utc).isoformat()
        cur = self._conn.execute(
            "UPDATE api_keys SET revoked = 1, revoked_at = ? WHERE key_id = ? AND revoked = 0",
            (now, key_id),
        )
        self._conn.commit()
        return cur.rowcount > 0

    def update_tier(self, org_id: str, tier: BillingTier) -> int:
        """Update tier for all active keys in an org."""
        cur = self._conn.execute(
            "UPDATE api_keys SET tier = ? WHERE org_id = ? AND revoked = 0",
            (tier.value, org_id),
        )
        self._conn.commit()
        return cur.rowcount

    # ── Subscriptions ───────────────────────────────────────────────────

    def save_subscription(
        self,
        org_id: str,
        tier: BillingTier,
        status: str = "active",
        stripe_subscription_id: str | None = None,
        stripe_customer_id: str | None = None,
        stripe_price_id: str | None = None,
        current_period_start: datetime | None = None,
        current_period_end: datetime | None = None,
    ) -> None:
        from uuid import uuid4
        now = datetime.now(timezone.utc)
        self._conn.execute(
            """INSERT OR REPLACE INTO subscriptions
               (subscription_id, org_id, tier, status, stripe_subscription_id,
                stripe_customer_id, stripe_price_id, current_period_start,
                current_period_end, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (uuid4().hex, org_id, tier.value, status, stripe_subscription_id,
             stripe_customer_id, stripe_price_id,
             current_period_start.isoformat() if current_period_start else None,
             current_period_end.isoformat() if current_period_end else None,
             now.isoformat()),
        )
        self._conn.commit()
        # Update all org keys to new tier
        self.update_tier(org_id, tier)

    def get_subscription(self, org_id: str) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM subscriptions WHERE org_id = ? ORDER BY created_at DESC LIMIT 1",
            (org_id,),
        ).fetchone()
        return dict(row) if row else None

    def get_subscription_by_stripe_id(self, stripe_sub_id: str) -> dict | None:
        row = self._conn.execute(
            "SELECT * FROM subscriptions WHERE stripe_subscription_id = ?",
            (stripe_sub_id,),
        ).fetchone()
        return dict(row) if row else None

    def update_subscription_status(self, stripe_sub_id: str, status: str) -> None:
        self._conn.execute(
            "UPDATE subscriptions SET status = ? WHERE stripe_subscription_id = ?",
            (status, stripe_sub_id),
        )
        self._conn.commit()
        # If canceled, downgrade org keys to free
        if status == "canceled":
            row = self._conn.execute(
                "SELECT org_id FROM subscriptions WHERE stripe_subscription_id = ?",
                (stripe_sub_id,),
            ).fetchone()
            if row:
                self.update_tier(row["org_id"], BillingTier.FREE)

    # ── Stats ───────────────────────────────────────────────────────────

    def get_stats(self) -> dict:
        total = self._conn.execute("SELECT COUNT(*) FROM api_keys").fetchone()[0]
        active = self._conn.execute(
            "SELECT COUNT(*) FROM api_keys WHERE revoked = 0"
        ).fetchone()[0]
        by_tier = {}
        for row in self._conn.execute(
            "SELECT tier, COUNT(*) as cnt FROM api_keys WHERE revoked = 0 GROUP BY tier"
        ).fetchall():
            by_tier[row["tier"]] = row["cnt"]
        return {"total_keys": total, "active_keys": active, "by_tier": by_tier}

    # ── Internal ────────────────────────────────────────────────────────

    def _row_to_key(self, row: sqlite3.Row) -> APIKey:
        return APIKey(
            key_id=row["key_id"],
            key_hash=row["key_hash"],
            key_prefix=row["key_prefix"],
            org_id=row["org_id"],
            tier=BillingTier(row["tier"]),
            name=row["name"],
            created_at=datetime.fromisoformat(row["created_at"]),
            expires_at=datetime.fromisoformat(row["expires_at"]) if row["expires_at"] else None,
            revoked=bool(row["revoked"]),
            revoked_at=datetime.fromisoformat(row["revoked_at"]) if row["revoked_at"] else None,
            last_used_at=datetime.fromisoformat(row["last_used_at"]) if row["last_used_at"] else None,
            stripe_customer_id=row["stripe_customer_id"],
            stripe_subscription_id=row["stripe_subscription_id"],
            trial_started_at=datetime.fromisoformat(row["trial_started_at"]) if row["trial_started_at"] else None,
            trial_ends_at=datetime.fromisoformat(row["trial_ends_at"]) if row["trial_ends_at"] else None,
        )
