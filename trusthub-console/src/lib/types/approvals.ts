export interface Approval {
  approval_id: string;
  agent: string;
  action: string;
  resource: string;
  details: string;
  rule: string;
  needed: number;
  state: "waiting" | "approved" | "refused" | "used" | "expired";
  votes: { person: string; approve: boolean; at: number; this_key: boolean }[];
  asked_at: number;
  expires_at: number;
}

export interface DecisionEntry {
  n: number;
  at: string;
  kind: string;
  facts: Record<string, unknown>;
  hash: string;
}
