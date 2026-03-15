export interface AdrStats {
  total_alerts: number;
  open_alerts: number;
  total_incidents: number;
  unresolved_incidents: number;
  quarantined_count: number;
  monitored_identities: number;
}

export interface BehaviorEvent {
  event_id: string;
  identity_did: string;
  event_type: string;
  action: string;
  resource: string;
  risk_score: number;
  metadata: Record<string, unknown>;
  timestamp: string;
}

export interface BehaviorProfile {
  identity_did: string;
  anomaly_score: number;
  baseline_deviation: number;
  total_events: number;
  risk_level: "low" | "medium" | "high" | "critical";
  status: "normal" | "monitoring" | "quarantined";
  last_activity: string;
  created_at: string;
}

export interface ThreatAlert {
  alert_id: string;
  identity_did: string;
  severity: "low" | "medium" | "high" | "critical";
  alert_type: string;
  description: string;
  status: "open" | "investigating" | "resolved" | "dismissed";
  triggered_at: string;
  resolved_at?: string;
}

export interface QuarantinedIdentity {
  identity_did: string;
  reason: string;
  quarantined_at: string;
}

export interface Incident {
  incident_id: string;
  identity_did: string;
  alert_id?: string;
  action: string;
  status: "open" | "resolved";
  reason: string;
  notes?: string;
  created_at: string;
  resolved_at?: string;
}
