export interface JurisdictionConfig {
  jurisdiction_code: string;
  name: string;
  regulatory_body: string;
  regulatory_body_did: string;
  recognized_asset_types: string[];
  required_credentials: string[];
  aml_framework: string;
}

export interface TrustRecord {
  source_jurisdiction: string;
  target_jurisdiction: string;
  trust_level: "mutual" | "one-way" | "provisional";
  recognized_credentials: string[];
  established_at: string;
}

export interface PropertyCredential {
  credential_id: string;
  issuer_did: string;
  subject_did: string;
  asset_type: string;
  jurisdiction: string;
  asset_identifier: string;
  asset_description: string;
  valuation?: number;
  valuation_currency: string;
  issued_at: string;
  status: string;
}

export interface RegulatoryAttestation {
  attestation_id: string;
  regulator_did: string;
  subject_did: string;
  credential_id: string;
  jurisdiction: string;
  attestation_type: string;
  requirements_met: string[];
  issued_at: string;
  status: string;
}

export interface RWAToken {
  token_id: string;
  owner_did: string;
  credential_id: string;
  token_standard: string;
  chain_id: string;
  contract_address: string;
  jurisdiction: string;
  status: string;
  created_at: string;
}

export interface TransferDecision {
  transfer_id: string;
  asset_credential_id: string;
  sender_did: string;
  receiver_did: string;
  source_jurisdiction: string;
  target_jurisdiction: string;
  status: string;
  compliance_proof_id?: string;
  reasons: string[];
  created_at: string;
}

export interface ComplianceProof {
  proof_id: string;
  transfer_id: string;
  credential_id: string;
  source_jurisdiction: string;
  target_jurisdiction: string;
  source_checks: Record<string, unknown>;
  target_checks: Record<string, unknown>;
  federation_verified: boolean;
  proof_hash: string;
  generated_at: string;
}

export interface ComplianceRule {
  id: string;
  jurisdiction: string;
  rule_type: string;
  description: string;
  parameters: Record<string, unknown>;
}

export interface ComplianceCheckResult {
  credential_id: string;
  source_jurisdiction: string;
  target_jurisdiction: string;
  source_checks: Record<string, unknown>;
  target_checks: Record<string, unknown>;
  federation_verified: boolean;
  all_checks_passed: boolean;
  reasons: string[];
  dry_run: boolean;
}

export interface GovernanceRecord {
  record_id: string;
  record_type: string;
  actor_did: string;
  subject_id: string;
  jurisdiction: string;
  payload: Record<string, unknown>;
  hash: string;
  prev_hash?: string;
  created_at: string;
}

export interface GovernanceChainVerification {
  valid: boolean;
  records_checked: number;
  errors: string[];
}

export interface RWASubscription {
  org_id: string;
  access: "paid" | "trial";
  tier: string;
  trial_days_remaining: number | null;
  trial_started_at: string | null;
}
