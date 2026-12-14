"""Incident responder — automated response to detected threats."""

from __future__ import annotations

from datetime import datetime, timezone

from trusthub.constants import ResponseAction, ThreatSeverity
from trusthub.adr.detector import BehaviorMonitor, one_at_a_time
from trusthub.adr.models import BehaviorEvent, IncidentRecord, ThreatAlert
from trusthub.adr.slow import SlowMisuse


class IncidentResponder:
    """Executes automated responses to threat alerts.

    Works with the BehaviorMonitor to quarantine identities,
    revoke sessions, and escalate incidents. Applies the same
    response logic to humans and agents alike. Incidents are stored in the monitor's
    database, so they survive a restart.
    """

    def __init__(self, monitor: BehaviorMonitor, slow: SlowMisuse | None = None) -> None:
        """``slow`` also looks for agents that quietly leave their usual work over days."""
        self._monitor = monitor
        self.slow = slow
        self._conn = monitor._conn
        self._lock = monitor._lock
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                identity_did TEXT NOT NULL,
                resolved INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_incidents_did ON incidents(identity_did);
        """)
        self._conn.commit()

    @property
    def monitor(self) -> BehaviorMonitor:
        return self._monitor

    @one_at_a_time
    def observe(self, event: BehaviorEvent, can_block: bool = False) -> IncidentRecord | None:
        """Record an event, detect threats and respond. This is the usual entry point.

        Args:
            event: What the identity did.
            can_block: True if the caller will refuse the request when the incident's
                action is BLOCK_REQUEST. Otherwise the incident is recorded as an alert,
                because nothing was blocked.

        Returns the incident if a threat was detected, None otherwise.
        Raises AgentQuarantinedError if the identity is quarantined.
        """
        alert = self._monitor.record_event(event)
        slow = self.slow.see(event) if self.slow else None
        if slow:
            self._monitor._persist_alert(slow)
            if alert is None or slow.recommended_action == ResponseAction.QUARANTINE:
                alert = slow
        if alert is None:
            return None
        return self.auto_respond(alert, can_block=can_block)

    @one_at_a_time
    def respond(self, alert: ThreatAlert) -> IncidentRecord:
        """Execute the recommended response action for a threat alert.

        Returns an IncidentRecord documenting what was done.
        """
        action = alert.recommended_action

        # Execute response based on action type
        if action == ResponseAction.QUARANTINE:
            self._monitor.quarantine(
                alert.identity_did,
                reason=f"Auto-quarantine: {alert.threat_type.value} "
                       f"(severity={alert.severity.value}, confidence={alert.confidence:.2f})",
            )
        elif action == ResponseAction.REVOKE_SESSION:
            # Session revocation would be handled by SessionManager
            # We record the intent; gateway middleware checks this
            pass
        elif action == ResponseAction.DISABLE_IDENTITY:
            self._monitor.quarantine(
                alert.identity_did,
                reason=f"Identity disabled: {alert.threat_type.value}",
            )

        incident = IncidentRecord(
            alert=alert,
            action_taken=action,
        )
        self._save(incident)
        return incident

    @one_at_a_time
    def auto_respond(self, alert: ThreatAlert, can_block: bool = True) -> IncidentRecord:
        """Automatically determine and execute the best response.

        Escalates the recommended action if the identity has several high or critical
        alerts in the last 24 hours, counted from its last release from quarantine.
        Medium alerts (unusual volume, unusual behavior, repeated refusals) do not count:
        a busy or misconfigured agent should be looked at, not shut off.
        """
        recent_count = self._monitor.count_serious_alerts(alert.identity_did)

        action = alert.recommended_action

        # Escalation logic
        if recent_count >= 5 and action in (ResponseAction.LOG_ONLY, ResponseAction.ALERT):
            action = ResponseAction.BLOCK_REQUEST
        if recent_count >= 10 and action != ResponseAction.QUARANTINE:
            action = ResponseAction.QUARANTINE

        # Create escalated alert if action changed
        if action != alert.recommended_action:
            alert = ThreatAlert(
                identity_did=alert.identity_did,
                entity_type=alert.entity_type,
                threat_type=alert.threat_type,
                severity=ThreatSeverity.HIGH if alert.severity == ThreatSeverity.MEDIUM else alert.severity,
                confidence=alert.confidence,
                description=f"[ESCALATED] {alert.description} (repeat offender: {recent_count} alerts)",
                evidence=alert.evidence,
                recommended_action=action,
            )
        if not can_block and action in (ResponseAction.BLOCK_REQUEST, ResponseAction.THROTTLE):
            alert = alert.model_copy(update={"recommended_action": ResponseAction.ALERT})

        return self.respond(alert)

    @one_at_a_time
    def get_incidents(
        self,
        identity_did: str | None = None,
        limit: int = 50,
    ) -> list[IncidentRecord]:
        """Get incident records, newest first, optionally filtered by identity."""
        where, params = "", (limit,)
        if identity_did:
            where, params = "WHERE identity_did = ?", (identity_did, limit)
        rows = self._conn.execute(
            f"SELECT record_json FROM incidents {where} "
            "ORDER BY created_at DESC, rowid DESC LIMIT ?",
            params,
        ).fetchall()
        return [IncidentRecord.model_validate_json(r["record_json"]) for r in rows]

    @one_at_a_time
    def count_unresolved(self) -> int:
        """How many incidents still need a person to look at them."""
        return self._conn.execute(
            "SELECT COUNT(*) FROM incidents WHERE resolved = 0"
        ).fetchone()[0]

    @one_at_a_time
    def resolve_incident(
        self,
        incident_id: str,
        notes: str = "",
        unquarantine: bool = False,
    ) -> IncidentRecord | None:
        """Mark an incident as resolved."""
        row = self._conn.execute(
            "SELECT record_json FROM incidents WHERE incident_id = ?", (incident_id,)
        ).fetchone()
        if row is None:
            return None
        incident = IncidentRecord.model_validate_json(row["record_json"])
        resolved = incident.model_copy(update={
            "resolved": True,
            "resolved_at": datetime.now(timezone.utc),
            "resolution_notes": notes,
        })
        self._save(resolved)
        if unquarantine:
            self.release(incident.alert.identity_did)
        return resolved

    @one_at_a_time
    def release(self, identity_did: str, was_attack: bool = False) -> None:
        """A person lets an identity act again. After an attack, its work is learned anew."""
        self._monitor.unquarantine(identity_did)
        if self.slow:
            self.slow.release(identity_did, was_attack)

    def _save(self, incident: IncidentRecord) -> None:
        self._conn.execute(
            """INSERT INTO incidents (incident_id, identity_did, resolved, created_at, record_json)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(incident_id) DO UPDATE SET
                   resolved = excluded.resolved, record_json = excluded.record_json""",
            (
                incident.incident_id,
                incident.alert.identity_did,
                int(incident.resolved),
                incident.created_at.isoformat(),
                incident.model_dump_json(),
            ),
        )
        self._conn.commit()
