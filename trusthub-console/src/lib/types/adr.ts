// These mirror the gateway's answers under /console/adr.

export type Severity = "low" | "medium" | "high" | "critical";

export interface AdrStats {
  total_events: number;
  total_alerts: number;
  quarantined_identities: number;
  monitored_identities: number;
  unresolved_incidents: number;
}

export interface MonitoredIdentity {
  identity_did: string;
  entity_type: string;
  total_events: number;
  last_activity: string;
  anomaly_score: number;
  baseline_ready: boolean;
  quarantined: boolean;
}

export interface ThreatAlert {
  alert_id: string;
  identity_did: string;
  entity_type: string;
  threat_type: string;
  severity: Severity;
  confidence: number;
  description: string;
  recommended_action: string;
  timestamp: string;
}

export interface QuarantinedIdentity {
  identity_did: string;
  reason: string;
  quarantined_at: string;
}

export interface Incident {
  incident_id: string;
  alert: ThreatAlert;
  action_taken: string;
  resolved: boolean;
  resolved_at: string | null;
  resolution_notes: string;
  created_at: string;
}

/** Agents that quietly leave their usual work. */
export interface SlowMisuse {
  mode: "off" | "warn" | "stop";
  agents: number;
  learned: number;
}
