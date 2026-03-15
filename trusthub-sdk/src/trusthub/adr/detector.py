"""Behavior monitor — runtime behavioral analysis for humans and agents."""

from __future__ import annotations

import sqlite3
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

from trusthub.constants import (
    BehaviorEventType,
    DEFAULT_ADR_DB,
    DEFAULT_ANOMALY_THRESHOLD,
    DEFAULT_BEHAVIOR_WINDOW_SECONDS,
    DEFAULT_KEYSTORE_DIR,
    DEFAULT_MAX_EVENTS_PER_WINDOW,
    EntityType,
    ResponseAction,
    ThreatSeverity,
    ThreatType,
)
from trusthub.exceptions import AgentQuarantinedError, BehaviorProfileError
from trusthub.adr.models import (
    BehaviorBaseline,
    BehaviorEvent,
    BehaviorProfile,
    ThreatAlert,
)


# Events that are inherently suspicious
_THREAT_EVENT_MAP: dict[BehaviorEventType, ThreatType] = {
    BehaviorEventType.CONTEXT_INJECTION_ATTEMPT: ThreatType.CONTEXT_INJECTION,
    BehaviorEventType.DATA_EXFILTRATION_ATTEMPT: ThreatType.DATA_EXFILTRATION,
    BehaviorEventType.PRIVILEGE_ESCALATION_ATTEMPT: ThreatType.PRIVILEGE_ESCALATION,
    BehaviorEventType.SHADOW_ESCAPE_ATTEMPT: ThreatType.SHADOW_ESCAPE,
}

# Severity mapping for direct-threat events
_THREAT_SEVERITY: dict[ThreatType, ThreatSeverity] = {
    ThreatType.CONTEXT_INJECTION: ThreatSeverity.HIGH,
    ThreatType.DATA_EXFILTRATION: ThreatSeverity.CRITICAL,
    ThreatType.PRIVILEGE_ESCALATION: ThreatSeverity.HIGH,
    ThreatType.SHADOW_ESCAPE: ThreatSeverity.CRITICAL,
    ThreatType.IDENTITY_SPOOFING: ThreatSeverity.CRITICAL,
    ThreatType.CREDENTIAL_STUFFING: ThreatSeverity.HIGH,
    ThreatType.BRUTE_FORCE: ThreatSeverity.MEDIUM,
    ThreatType.SESSION_HIJACK: ThreatSeverity.HIGH,
    ThreatType.ANOMALOUS_BEHAVIOR: ThreatSeverity.MEDIUM,
    ThreatType.SKILL_TAMPERING: ThreatSeverity.HIGH,
    ThreatType.UNAUTHORIZED_DELEGATION: ThreatSeverity.MEDIUM,
    ThreatType.REPLAY_ATTACK: ThreatSeverity.HIGH,
    ThreatType.RATE_ABUSE: ThreatSeverity.LOW,
    ThreatType.SOCIAL_ENGINEERING: ThreatSeverity.HIGH,
}

# Recommended actions by severity
_SEVERITY_ACTION: dict[ThreatSeverity, ResponseAction] = {
    ThreatSeverity.LOW: ResponseAction.LOG_ONLY,
    ThreatSeverity.MEDIUM: ResponseAction.ALERT,
    ThreatSeverity.HIGH: ResponseAction.BLOCK_REQUEST,
    ThreatSeverity.CRITICAL: ResponseAction.QUARANTINE,
}


class BehaviorMonitor:
    """Monitors behavioral patterns for all identity types.

    Applies the same detection pipeline to humans, agents, organizations,
    and orchestrators. The anomaly scoring adapts to each identity's
    individual baseline.
    """

    def __init__(
        self,
        path: Path | None = None,
        window_seconds: int = DEFAULT_BEHAVIOR_WINDOW_SECONDS,
        anomaly_threshold: float = DEFAULT_ANOMALY_THRESHOLD,
        max_events_per_window: int = DEFAULT_MAX_EVENTS_PER_WINDOW,
    ) -> None:
        if path is None:
            path = Path.home() / DEFAULT_KEYSTORE_DIR / DEFAULT_ADR_DB
        path.parent.mkdir(parents=True, exist_ok=True)
        self._path = path
        self._window_seconds = window_seconds
        self._anomaly_threshold = anomaly_threshold
        self._max_events_per_window = max_events_per_window
        self._conn = sqlite3.connect(str(path))
        self._conn.row_factory = sqlite3.Row
        self._init_db()
        self._profiles: dict[str, BehaviorProfile] = {}

    def _init_db(self) -> None:
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS behavior_events (
                event_id TEXT PRIMARY KEY,
                identity_did TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                event_type TEXT NOT NULL,
                resource TEXT DEFAULT '',
                details_json TEXT DEFAULT '{}',
                ip_address TEXT,
                user_agent TEXT,
                timestamp TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_events_did ON behavior_events(identity_did);
            CREATE INDEX IF NOT EXISTS idx_events_ts ON behavior_events(timestamp);

            CREATE TABLE IF NOT EXISTS threat_alerts (
                alert_id TEXT PRIMARY KEY,
                identity_did TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                threat_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                confidence REAL NOT NULL,
                description TEXT NOT NULL,
                evidence_json TEXT DEFAULT '[]',
                recommended_action TEXT NOT NULL,
                timestamp TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_alerts_did ON threat_alerts(identity_did);

            CREATE TABLE IF NOT EXISTS quarantined_identities (
                identity_did TEXT PRIMARY KEY,
                quarantined_at TEXT NOT NULL,
                reason TEXT NOT NULL
            );
        """)
        self._conn.commit()

    def record_event(self, event: BehaviorEvent) -> ThreatAlert | None:
        """Record a behavioral event and run threat detection.

        Returns a ThreatAlert if a threat is detected, None otherwise.
        Raises AgentQuarantinedError if the identity is quarantined.
        """
        # Check quarantine
        if self._is_quarantined(event.identity_did):
            raise AgentQuarantinedError(
                f"Identity {event.identity_did} is quarantined"
            )

        # Persist event
        self._conn.execute(
            """INSERT INTO behavior_events
               (event_id, identity_did, entity_type, event_type, resource,
                details_json, ip_address, user_agent, timestamp)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                event.event_id,
                event.identity_did,
                event.entity_type.value,
                event.event_type.value,
                event.resource,
                str(event.details) if event.details else "{}",
                event.ip_address,
                event.user_agent,
                event.timestamp.isoformat(),
            ),
        )
        self._conn.commit()

        # Update in-memory profile
        profile = self._get_or_create_profile(event.identity_did, event.entity_type)
        profile.recent_events.append(event)
        # Trim to window
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=self._window_seconds)
        profile.recent_events = [e for e in profile.recent_events if e.timestamp >= cutoff]
        profile.last_updated = datetime.now(timezone.utc)

        # Run detection pipeline
        alert = self._detect_threats(event, profile)
        if alert:
            self._persist_alert(alert)
        return alert

    def get_profile(self, identity_did: str) -> BehaviorProfile | None:
        """Get the behavior profile for an identity."""
        return self._profiles.get(identity_did)

    def get_alerts(
        self,
        identity_did: str | None = None,
        limit: int = 50,
    ) -> list[ThreatAlert]:
        """Get threat alerts, optionally filtered by identity."""
        if identity_did:
            rows = self._conn.execute(
                "SELECT * FROM threat_alerts WHERE identity_did = ? ORDER BY timestamp DESC LIMIT ?",
                (identity_did, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM threat_alerts ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._row_to_alert(r) for r in rows]

    def quarantine(self, identity_did: str, reason: str) -> None:
        """Quarantine an identity — blocks all further requests."""
        self._conn.execute(
            "INSERT OR REPLACE INTO quarantined_identities (identity_did, quarantined_at, reason) VALUES (?, ?, ?)",
            (identity_did, datetime.now(timezone.utc).isoformat(), reason),
        )
        self._conn.commit()
        if identity_did in self._profiles:
            self._profiles[identity_did].quarantined = True
            self._profiles[identity_did].quarantined_at = datetime.now(timezone.utc)

    def unquarantine(self, identity_did: str) -> None:
        """Remove an identity from quarantine."""
        self._conn.execute(
            "DELETE FROM quarantined_identities WHERE identity_did = ?",
            (identity_did,),
        )
        self._conn.commit()
        if identity_did in self._profiles:
            self._profiles[identity_did].quarantined = False
            self._profiles[identity_did].quarantined_at = None

    def is_quarantined(self, identity_did: str) -> bool:
        """Check if an identity is quarantined."""
        return self._is_quarantined(identity_did)

    def get_stats(self) -> dict:
        """Get ADR statistics."""
        total_events = self._conn.execute("SELECT COUNT(*) FROM behavior_events").fetchone()[0]
        total_alerts = self._conn.execute("SELECT COUNT(*) FROM threat_alerts").fetchone()[0]
        quarantined = self._conn.execute("SELECT COUNT(*) FROM quarantined_identities").fetchone()[0]

        severity_counts = {}
        for row in self._conn.execute(
            "SELECT severity, COUNT(*) as cnt FROM threat_alerts GROUP BY severity"
        ).fetchall():
            severity_counts[row["severity"]] = row["cnt"]

        threat_type_counts = {}
        for row in self._conn.execute(
            "SELECT threat_type, COUNT(*) as cnt FROM threat_alerts GROUP BY threat_type"
        ).fetchall():
            threat_type_counts[row["threat_type"]] = row["cnt"]

        return {
            "total_events": total_events,
            "total_alerts": total_alerts,
            "quarantined_identities": quarantined,
            "active_profiles": len(self._profiles),
            "alerts_by_severity": severity_counts,
            "alerts_by_threat_type": threat_type_counts,
        }

    # ── Detection pipeline ──

    def _detect_threats(
        self, event: BehaviorEvent, profile: BehaviorProfile
    ) -> ThreatAlert | None:
        """Run all detection rules against an event and its profile."""
        # Rule 1: Direct threat events (injection, exfil, escalation, escape)
        if event.event_type in _THREAT_EVENT_MAP:
            threat_type = _THREAT_EVENT_MAP[event.event_type]
            severity = _THREAT_SEVERITY[threat_type]
            return ThreatAlert(
                identity_did=event.identity_did,
                entity_type=event.entity_type,
                threat_type=threat_type,
                severity=severity,
                confidence=0.9,
                description=f"{threat_type.value} detected for {event.entity_type.value} {event.identity_did}",
                evidence=[event.event_id],
                recommended_action=_SEVERITY_ACTION[severity],
            )

        # Rule 2: Rate abuse — too many events in window
        if len(profile.recent_events) > self._max_events_per_window:
            return ThreatAlert(
                identity_did=event.identity_did,
                entity_type=event.entity_type,
                threat_type=ThreatType.RATE_ABUSE,
                severity=ThreatSeverity.MEDIUM,
                confidence=0.8,
                description=(
                    f"Rate abuse: {len(profile.recent_events)} events in "
                    f"{self._window_seconds}s window for {event.entity_type.value}"
                ),
                evidence=[e.event_id for e in profile.recent_events[-5:]],
                recommended_action=ResponseAction.THROTTLE,
            )

        # Rule 3: Brute force — repeated failed login attempts (humans + agents)
        if event.event_type == BehaviorEventType.LOGIN_ATTEMPT:
            failed_logins = [
                e for e in profile.recent_events
                if e.event_type == BehaviorEventType.LOGIN_ATTEMPT
                and e.details.get("success") == "false"
            ]
            if len(failed_logins) >= 5:
                return ThreatAlert(
                    identity_did=event.identity_did,
                    entity_type=event.entity_type,
                    threat_type=ThreatType.BRUTE_FORCE,
                    severity=ThreatSeverity.HIGH,
                    confidence=0.85,
                    description=f"Brute force: {len(failed_logins)} failed logins in window",
                    evidence=[e.event_id for e in failed_logins],
                    recommended_action=ResponseAction.BLOCK_REQUEST,
                )

        # Rule 4: Anomalous behavior — deviation from baseline
        anomaly_score = self._compute_anomaly_score(event, profile)
        profile.anomaly_score = anomaly_score
        if anomaly_score >= self._anomaly_threshold:
            return ThreatAlert(
                identity_did=event.identity_did,
                entity_type=event.entity_type,
                threat_type=ThreatType.ANOMALOUS_BEHAVIOR,
                severity=ThreatSeverity.MEDIUM,
                confidence=anomaly_score,
                description=(
                    f"Anomalous behavior score {anomaly_score:.2f} for "
                    f"{event.entity_type.value} {event.identity_did}"
                ),
                evidence=[event.event_id],
                recommended_action=ResponseAction.ALERT,
            )

        return None

    def _compute_anomaly_score(
        self, event: BehaviorEvent, profile: BehaviorProfile
    ) -> float:
        """Compute an anomaly score based on deviation from baseline.

        Returns 0.0 (normal) to 1.0 (highly anomalous).
        """
        baseline = profile.baseline
        if baseline.sample_count < 10:
            return 0.0  # not enough data to judge

        scores = []

        # Factor 1: event rate deviation
        current_rate = len(profile.recent_events)
        if baseline.std_events_per_window > 0:
            z_score = abs(current_rate - baseline.avg_events_per_window) / baseline.std_events_per_window
            scores.append(min(z_score / 3.0, 1.0))  # normalize to 0-1

        # Factor 2: unusual event type
        event_freq = baseline.common_event_types.get(event.event_type.value, 0.0)
        if event_freq < 0.05:  # <5% frequency in baseline
            scores.append(0.8)
        elif event_freq < 0.1:
            scores.append(0.4)

        # Factor 3: unusual resource access
        if event.resource and baseline.common_resources:
            resource_freq = baseline.common_resources.get(event.resource, 0.0)
            if resource_freq < 0.02:
                scores.append(0.6)

        # Factor 4: unusual hour (UTC)
        if baseline.typical_hours:
            current_hour = event.timestamp.hour
            if current_hour not in baseline.typical_hours:
                scores.append(0.3)

        return sum(scores) / max(len(scores), 1)

    def update_baseline(self, identity_did: str) -> BehaviorBaseline:
        """Recompute the baseline for an identity from historical events."""
        rows = self._conn.execute(
            "SELECT * FROM behavior_events WHERE identity_did = ? ORDER BY timestamp DESC LIMIT 1000",
            (identity_did,),
        ).fetchall()

        if not rows:
            return BehaviorBaseline()

        # Compute event type frequencies
        event_types = Counter(r["event_type"] for r in rows)
        total = len(rows)
        type_freqs = {k: v / total for k, v in event_types.items()}

        # Resource frequencies
        resources = Counter(r["resource"] for r in rows if r["resource"])
        resource_freqs = {k: v / total for k, v in resources.items()}

        # Typical hours
        hours = Counter(datetime.fromisoformat(r["timestamp"]).hour for r in rows)
        typical_hours = [h for h, c in hours.items() if c / total >= 0.05]

        # Events per window estimation
        if total >= 2:
            first_ts = datetime.fromisoformat(rows[-1]["timestamp"])
            last_ts = datetime.fromisoformat(rows[0]["timestamp"])
            span = (last_ts - first_ts).total_seconds()
            if span > 0:
                windows = span / self._window_seconds
                avg_rate = total / max(windows, 1)
            else:
                avg_rate = float(total)
        else:
            avg_rate = float(total)

        baseline = BehaviorBaseline(
            avg_events_per_window=avg_rate,
            std_events_per_window=avg_rate * 0.5,  # rough estimate
            common_event_types=type_freqs,
            common_resources=resource_freqs,
            typical_hours=typical_hours,
            sample_count=total,
        )

        if identity_did in self._profiles:
            self._profiles[identity_did].baseline = baseline
        return baseline

    # ── Helpers ──

    def _get_or_create_profile(
        self, identity_did: str, entity_type: EntityType
    ) -> BehaviorProfile:
        if identity_did not in self._profiles:
            self._profiles[identity_did] = BehaviorProfile(
                identity_did=identity_did,
                entity_type=entity_type,
            )
        return self._profiles[identity_did]

    def _is_quarantined(self, identity_did: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM quarantined_identities WHERE identity_did = ?",
            (identity_did,),
        ).fetchone()
        return row is not None

    def _persist_alert(self, alert: ThreatAlert) -> None:
        self._conn.execute(
            """INSERT INTO threat_alerts
               (alert_id, identity_did, entity_type, threat_type, severity,
                confidence, description, evidence_json, recommended_action, timestamp)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                alert.alert_id,
                alert.identity_did,
                alert.entity_type.value,
                alert.threat_type.value,
                alert.severity.value,
                alert.confidence,
                alert.description,
                str(alert.evidence),
                alert.recommended_action.value,
                alert.timestamp.isoformat(),
            ),
        )
        self._conn.commit()

    def _row_to_alert(self, row: sqlite3.Row) -> ThreatAlert:
        return ThreatAlert(
            alert_id=row["alert_id"],
            identity_did=row["identity_did"],
            entity_type=EntityType(row["entity_type"]),
            threat_type=ThreatType(row["threat_type"]),
            severity=ThreatSeverity(row["severity"]),
            confidence=row["confidence"],
            description=row["description"],
            recommended_action=ResponseAction(row["recommended_action"]),
            timestamp=datetime.fromisoformat(row["timestamp"]),
        )

    def close(self) -> None:
        self._conn.close()
