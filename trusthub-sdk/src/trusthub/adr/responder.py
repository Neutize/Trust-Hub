"""Incident responder — automated response to detected threats."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from trusthub.constants import (
    DEFAULT_ADR_DB,
    DEFAULT_KEYSTORE_DIR,
    ResponseAction,
    ThreatSeverity,
)
from trusthub.adr.detector import BehaviorMonitor
from trusthub.adr.models import IncidentRecord, ThreatAlert


class IncidentResponder:
    """Executes automated responses to threat alerts.

    Works with the BehaviorMonitor to quarantine identities,
    revoke sessions, and escalate incidents. Applies the same
    response logic to humans and agents alike.
    """

    def __init__(self, monitor: BehaviorMonitor) -> None:
        self._monitor = monitor
        self._incidents: list[IncidentRecord] = []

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
        self._incidents.append(incident)
        return incident

    def auto_respond(self, alert: ThreatAlert) -> IncidentRecord:
        """Automatically determine and execute the best response.

        Escalates the recommended action if the identity has
        multiple recent alerts.
        """
        # Check for repeat offender — escalate if multiple alerts
        recent_alerts = self._monitor.get_alerts(identity_did=alert.identity_did, limit=10)
        recent_count = len(recent_alerts)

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

        return self.respond(alert)

    def get_incidents(
        self,
        identity_did: str | None = None,
        limit: int = 50,
    ) -> list[IncidentRecord]:
        """Get incident records, optionally filtered by identity."""
        if identity_did:
            return [i for i in self._incidents if i.alert.identity_did == identity_did][-limit:]
        return self._incidents[-limit:]

    def resolve_incident(
        self,
        incident_id: str,
        notes: str = "",
        unquarantine: bool = False,
    ) -> IncidentRecord | None:
        """Mark an incident as resolved."""
        for i, incident in enumerate(self._incidents):
            if incident.incident_id == incident_id:
                resolved = IncidentRecord(
                    incident_id=incident.incident_id,
                    alert=incident.alert,
                    action_taken=incident.action_taken,
                    resolved=True,
                    resolved_at=datetime.now(timezone.utc),
                    resolution_notes=notes,
                    created_at=incident.created_at,
                )
                self._incidents[i] = resolved
                if unquarantine:
                    self._monitor.unquarantine(incident.alert.identity_did)
                return resolved
        return None
