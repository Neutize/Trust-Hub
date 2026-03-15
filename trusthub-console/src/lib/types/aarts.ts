export interface AARTSPolicy {
  policy_id: string;
  name: string;
  description: string;
  policy_type: "access" | "rate_limit" | "content_filter" | "behavioral";
  rules: Record<string, unknown>;
  priority: number;
  enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface AARTSRequest {
  request_id: string;
  agent_did: string;
  action: string;
  resource: string;
  context: Record<string, unknown>;
}

export interface AARTSResponse {
  request_id: string;
  decision: "allow" | "deny" | "challenge";
  policies_evaluated: string[];
  reason?: string;
  evaluated_at: string;
}

export interface SecurityEngineStatus {
  status: "running" | "degraded" | "stopped";
  policies_loaded: number;
  requests_processed: number;
  requests_denied: number;
  avg_latency_ms: number;
  uptime_seconds: number;
  last_updated: string;
}
