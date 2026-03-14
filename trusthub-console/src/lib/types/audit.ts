export interface AuditEntry {
  entry_id: string;
  timestamp: string;
  agent_did: string;
  peer_did?: string;
  action: string;
  action_hash?: string;
  result: "success" | "failure" | "error" | "started" | "decided";
  previous_hash?: string;
  entry_hash?: string;
  metadata?: Record<string, unknown>;
}

export interface AuditStats {
  total: number;
  by_action: Record<string, number>;
  by_result: Record<string, number>;
  unique_agents: number;
}

export interface AuditVerifyResult {
  valid: boolean;
  entries_checked: number;
  errors: string[];
}
