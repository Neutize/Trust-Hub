export interface JurisdictionConfig {
  jurisdiction_id: string;
  name: string;
  country_code: string;
  regulatory_framework: string;
  trust_status: "pending" | "established" | "suspended" | "revoked";
  compliance_requirements: string[];
  created_at: string;
  updated_at: string;
}

export interface PropertyCredential {
  credential_id: string;
  property_id: string;
  jurisdiction_id: string;
  owner_did: string;
  property_type: string;
  status: "active" | "suspended" | "revoked" | "expired";
  valuation?: number;
  currency?: string;
  issued_at: string;
  expires_at?: string;
}

export interface RegulatoryAttestation {
  attestation_id: string;
  jurisdiction_id: string;
  attester_did: string;
  subject_did: string;
  attestation_type: string;
  status: "valid" | "expired" | "revoked";
  evidence_hash?: string;
  issued_at: string;
  expires_at?: string;
}

export interface RWAToken {
  token_id: string;
  credential_id: string;
  jurisdiction_id: string;
  owner_did: string;
  asset_type: string;
  token_standard: string;
  valuation: number;
  currency: string;
  status: "active" | "frozen" | "redeemed";
  created_at: string;
}

export interface TransferDecision {
  transfer_id: string;
  token_id: string;
  from_did: string;
  to_did: string;
  from_jurisdiction: string;
  to_jurisdiction: string;
  status: "pending" | "approved" | "denied" | "completed";
  compliance_result?: string;
  created_at: string;
  completed_at?: string;
}

export interface ComplianceProof {
  proof_id: string;
  transfer_id: string;
  rules_evaluated: number;
  rules_passed: number;
  proof_hash: string;
  valid: boolean;
  details: Record<string, unknown>;
  generated_at: string;
}

export interface ComplianceRule {
  rule_id: string;
  jurisdiction_id: string;
  name: string;
  description: string;
  rule_type: string;
  severity: "mandatory" | "advisory";
  active: boolean;
  created_at: string;
}

export interface GovernanceRecord {
  record_id: string;
  jurisdiction_id: string;
  action: string;
  actor_did: string;
  subject_id: string;
  details: Record<string, unknown>;
  hash: string;
  prev_hash?: string;
  created_at: string;
}

export interface RWASubscription {
  subscription_id: string;
  org_id: string;
  tier: "trial" | "starter" | "professional" | "enterprise";
  status: "active" | "expired" | "cancelled";
  trial_days_remaining?: number;
  jurisdictions_limit: number;
  tokens_limit: number;
  started_at: string;
  expires_at?: string;
}
