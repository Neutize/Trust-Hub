export interface BehaviorEvent {
  event_id: string;
  agent_did: string;
  event_type: string;
  action: string;
  resource: string;
  risk_score: number;
  metadata: Record<string, unknown>;
  timestamp: string;
}

export interface BehaviorProfile {
  profile_id: string;
  agent_did: string;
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
  agent_did: string;
  severity: "low" | "medium" | "high" | "critical";
  alert_type: string;
  description: string;
  status: "open" | "investigating" | "resolved" | "dismissed";
  triggered_at: string;
  resolved_at?: string;
}

export interface IncidentResponse {
  incident_id: string;
  alert_id: string;
  agent_did: string;
  action: "quarantine" | "restrict" | "monitor" | "resolve";
  status: "pending" | "applied" | "reverted";
  reason: string;
  applied_by: string;
  applied_at: string;
}
