export interface AARTSPolicy {
  policy_id: string;
  name: string;
  description: string;
  entity_types: string[];
  required_skill_ids: string[];
  blocked_skill_ids: string[];
  max_anomaly_score: number;
  allowed_resources: string[];
  blocked_resources: string[];
  require_verified_skills: boolean;
  enabled: boolean;
}

export interface CreatePolicyPayload {
  name: string;
  description?: string;
  entity_types?: string[];
  required_skill_ids?: string[];
  blocked_skill_ids?: string[];
  max_anomaly_score?: number;
  allowed_resources?: string[];
  blocked_resources?: string[];
  require_verified_skills?: boolean;
}

export interface AARTSCheckRequest {
  identity_did: string;
  entity_type: string;
  resource: string;
  action: string;
  skill_ids?: string[];
  session_id?: string;
  metadata?: Record<string, string>;
}

export interface AARTSCheckResponse {
  request_id: string;
  decision: "allow" | "deny" | "modify" | "quarantine" | "needs_approval";
  approval_id: string | null;
  reason: string;
  modified_payload: Record<string, unknown> | null;
  alerts: string[];
  engine_version: string;
  evaluated_at: string;
}
