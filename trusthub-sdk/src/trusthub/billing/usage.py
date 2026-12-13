"""Usage metering — tracks API calls per key per day."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from trusthub.billing.models import BillingTier, TIER_LIMITS, UsageRecord


class UsageMeter:
    """Tracks and enforces usage limits per API key."""

    def __init__(self, path: Path | str | None = None):
        db_path = str(path) if path else ":memory:"
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS usage (
                key_id TEXT NOT NULL,
                org_id TEXT NOT NULL,
                date TEXT NOT NULL,
                request_count INTEGER NOT NULL DEFAULT 0,
                dids_created INTEGER NOT NULL DEFAULT 0,
                skills_registered INTEGER NOT NULL DEFAULT 0,
                last_request_at TEXT,
                PRIMARY KEY (key_id, date)
            );
            CREATE INDEX IF NOT EXISTS idx_usage_org_date ON usage(org_id, date);

            CREATE TABLE IF NOT EXISTS rate_window (
                key_id TEXT NOT NULL,
                window_start TEXT NOT NULL,
                request_count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (key_id)
            );
        """)
        self._conn.commit()

    def record_request(self, key_id: str, org_id: str, count: int = 1) -> None:
        """Record API requests. A batch call counts each item it carries."""
        now = datetime.now(timezone.utc)
        today = now.strftime("%Y-%m-%d")

        self._conn.execute(
            """INSERT INTO usage (key_id, org_id, date, request_count, last_request_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(key_id, date) DO UPDATE SET
                   request_count = request_count + excluded.request_count,
                   last_request_at = excluded.last_request_at""",
            (key_id, org_id, today, count, now.isoformat()),
        )
        self._conn.commit()

    def record_did_creation(self, key_id: str, org_id: str) -> None:
        """Record a DID creation event."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self._conn.execute(
            """INSERT INTO usage (key_id, org_id, date, dids_created)
               VALUES (?, ?, ?, 1)
               ON CONFLICT(key_id, date) DO UPDATE SET
                   dids_created = dids_created + 1""",
            (key_id, org_id, today),
        )
        self._conn.commit()

    def record_skill_registration(self, key_id: str, org_id: str) -> None:
        """Record a skill registration event."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self._conn.execute(
            """INSERT INTO usage (key_id, org_id, date, skills_registered)
               VALUES (?, ?, ?, 1)
               ON CONFLICT(key_id, date) DO UPDATE SET
                   skills_registered = skills_registered + 1""",
            (key_id, org_id, today),
        )
        self._conn.commit()

    def check_rate_limit(self, key_id: str, tier: BillingTier, limit: int | None = None) -> bool:
        """Check if the key, or any other name given for it, is over its per-minute limit.

        Returns True if within limits, False if exceeded.
        Uses a simple sliding window approach.
        """
        limits = TIER_LIMITS[tier]
        now = datetime.now(timezone.utc)

        row = self._conn.execute(
            "SELECT window_start, request_count FROM rate_window WHERE key_id = ?",
            (key_id,),
        ).fetchone()

        if row:
            window_start = datetime.fromisoformat(row["window_start"])
            elapsed = (now - window_start).total_seconds()
            if elapsed < 60:
                if row["request_count"] >= (limit or limits.requests_per_minute):
                    return False
                self._conn.execute(
                    "UPDATE rate_window SET request_count = request_count + 1 WHERE key_id = ?",
                    (key_id,),
                )
            else:
                self._conn.execute(
                    "UPDATE rate_window SET window_start = ?, request_count = 1 WHERE key_id = ?",
                    (now.isoformat(), key_id),
                )
        else:
            self._conn.execute(
                "INSERT INTO rate_window (key_id, window_start, request_count) VALUES (?, ?, 1)",
                (key_id, now.isoformat()),
            )

        self._conn.commit()
        return True

    def check_org_daily_limit(self, org_id: str, tier: BillingTier) -> bool:
        """Whether all keys of an organization together are within its daily limit."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        used = self._conn.execute(
            "SELECT COALESCE(SUM(request_count), 0) FROM usage WHERE org_id = ? AND date = ?",
            (org_id, today),
        ).fetchone()[0]
        return used < TIER_LIMITS[tier].requests_per_day

    def check_daily_limit(self, key_id: str, tier: BillingTier) -> bool:
        """Check if the key has exceeded its daily request limit.

        Returns True if within limits, False if exceeded.
        """
        limits = TIER_LIMITS[tier]
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        row = self._conn.execute(
            "SELECT request_count FROM usage WHERE key_id = ? AND date = ?",
            (key_id, today),
        ).fetchone()

        if row and row["request_count"] >= limits.requests_per_day:
            return False
        return True

    def get_usage_today(self, key_id: str) -> UsageRecord | None:
        """Get today's usage for a key."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        row = self._conn.execute(
            "SELECT * FROM usage WHERE key_id = ? AND date = ?",
            (key_id, today),
        ).fetchone()
        if not row:
            return None
        return UsageRecord(
            key_id=row["key_id"],
            org_id=row["org_id"],
            date=row["date"],
            request_count=row["request_count"],
            dids_created=row["dids_created"],
            skills_registered=row["skills_registered"],
            last_request_at=datetime.fromisoformat(row["last_request_at"]) if row["last_request_at"] else None,
        )

    def get_usage_for_org(self, org_id: str, days: int = 30) -> list[UsageRecord]:
        """Get usage history for an org over the last N days."""
        rows = self._conn.execute(
            """SELECT * FROM usage WHERE org_id = ?
               ORDER BY date DESC LIMIT ?""",
            (org_id, days),
        ).fetchall()
        return [
            UsageRecord(
                key_id=r["key_id"],
                org_id=r["org_id"],
                date=r["date"],
                request_count=r["request_count"],
                dids_created=r["dids_created"],
                skills_registered=r["skills_registered"],
            )
            for r in rows
        ]

    def get_org_totals(self, org_id: str) -> dict:
        """Get aggregate usage totals for an org."""
        row = self._conn.execute(
            """SELECT
                   COALESCE(SUM(request_count), 0) as total_requests,
                   COALESCE(SUM(dids_created), 0) as total_dids_created,
                   COALESCE(SUM(skills_registered), 0) as total_skills_registered
               FROM usage WHERE org_id = ?""",
            (org_id,),
        ).fetchone()
        return {
            "total_requests": row["total_requests"],
            "total_dids_created": row["total_dids_created"],
            "total_skills_registered": row["total_skills_registered"],
        }
