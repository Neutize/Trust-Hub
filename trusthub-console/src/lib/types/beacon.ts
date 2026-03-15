export interface ThreatBeacon {
  beacon_id: string;
  publisher_did: string;
  severity: "low" | "medium" | "high" | "critical";
  alert_type: string;
  title: string;
  description: string;
  indicators: string[];
  affected_systems: string[];
  status: "active" | "resolved" | "expired";
  published_at: string;
  expires_at?: string;
}

export interface BeaconSubscription {
  subscription_id: string;
  subscriber_did: string;
  alert_types: string[];
  min_severity: "low" | "medium" | "high" | "critical";
  active: boolean;
  created_at: string;
}
