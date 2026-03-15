import { apiClient } from "../api-client";
import type {
  JurisdictionConfig, TrustRecord, PropertyCredential, RegulatoryAttestation,
  RWAToken, TransferDecision, ComplianceProof, ComplianceRule,
  ComplianceCheckResult, GovernanceRecord, GovernanceChainVerification,
  RWASubscription,
} from "../types/rwa";

export const rwaApi = {
  // ── Subscription ──────────────────────────────────────────────────────

  getRWASubscription: () =>
    apiClient.get<RWASubscription>("/console/rwa/subscription"),

  // ── Jurisdictions ─────────────────────────────────────────────────────

  listJurisdictions: (params?: { limit?: number }) =>
    apiClient.get<{ jurisdictions: JurisdictionConfig[]; total: number }>("/console/rwa/jurisdictions", params as Record<string, string | number>),

  getJurisdiction: (code: string) =>
    apiClient.get<JurisdictionConfig>(`/console/rwa/jurisdictions/${code}`),

  registerJurisdiction: (payload: {
    jurisdiction_code: string;
    name: string;
    regulatory_body: string;
    regulatory_body_did: string;
    recognized_asset_types?: string[];
    required_credentials?: string[];
    aml_framework?: string;
  }) =>
    apiClient.post<JurisdictionConfig>("/console/rwa/jurisdictions", payload),

  establishTrust: (payload: {
    source_jurisdiction: string;
    target_jurisdiction: string;
    trust_level?: "mutual" | "one-way" | "provisional";
    recognized_credentials?: string[];
  }) =>
    apiClient.post<TrustRecord>("/console/rwa/jurisdictions/trust", payload),

  // ── Credentials ───────────────────────────────────────────────────────

  listCredentials: (params?: { jurisdiction?: string; subject_did?: string; limit?: number }) =>
    apiClient.get<{ credentials: PropertyCredential[]; total: number }>("/console/rwa/credentials", params as Record<string, string | number>),

  getCredential: (credentialId: string) =>
    apiClient.get<PropertyCredential>(`/console/rwa/credentials/${credentialId}`),

  issueCredential: (payload: {
    issuer_did: string;
    subject_did: string;
    asset_type: string;
    jurisdiction: string;
    asset_identifier: string;
    asset_description?: string;
    valuation?: number;
    valuation_currency?: string;
  }) =>
    apiClient.post<PropertyCredential>("/console/rwa/credentials", payload),

  // ── Attestations ──────────────────────────────────────────────────────

  listAttestations: (params?: { jurisdiction?: string; subject_did?: string; limit?: number }) =>
    apiClient.get<{ attestations: RegulatoryAttestation[]; total: number }>("/console/rwa/attestations", params as Record<string, string | number>),

  getAttestation: (attestationId: string) =>
    apiClient.get<RegulatoryAttestation>(`/console/rwa/attestations/${attestationId}`),

  submitAttestation: (payload: {
    regulator_did: string;
    subject_did: string;
    credential_id: string;
    jurisdiction: string;
    attestation_type?: string;
    requirements_met?: string[];
  }) =>
    apiClient.post<RegulatoryAttestation>("/console/rwa/attestations", payload),

  // ── Tokens ────────────────────────────────────────────────────────────

  listTokens: (params?: { owner_did?: string; jurisdiction?: string; limit?: number }) =>
    apiClient.get<{ tokens: RWAToken[]; total: number }>("/console/rwa/tokens", params as Record<string, string | number>),

  getToken: (tokenId: string) =>
    apiClient.get<RWAToken>(`/console/rwa/tokens/${tokenId}`),

  tokenizeAsset: (payload: {
    owner_did: string;
    credential_id: string;
    token_standard?: string;
    chain_id?: string;
    contract_address?: string;
  }) =>
    apiClient.post<RWAToken>("/console/rwa/tokens", payload),

  // ── Transfers ─────────────────────────────────────────────────────────

  requestTransfer: (payload: {
    asset_credential_id: string;
    sender_did: string;
    receiver_did: string;
    source_jurisdiction: string;
    target_jurisdiction: string;
  }) =>
    apiClient.post<{ decision: TransferDecision; compliance_proof?: ComplianceProof }>("/console/rwa/transfers", payload),

  getTransfer: (transferId: string) =>
    apiClient.get<{ transfer: TransferDecision; compliance_proof?: ComplianceProof }>(`/console/rwa/transfers/${transferId}`),

  getTransferProof: (transferId: string) =>
    apiClient.get<ComplianceProof>(`/console/rwa/transfers/${transferId}/proof`),

  // ── Compliance ────────────────────────────────────────────────────────

  listComplianceRules: (params?: { jurisdiction?: string; limit?: number }) =>
    apiClient.get<{ rules: ComplianceRule[]; total: number }>("/console/rwa/compliance/rules", params as Record<string, string | number>),

  addComplianceRule: (payload: {
    jurisdiction: string;
    rule_type: string;
    description?: string;
    parameters?: Record<string, unknown>;
  }) =>
    apiClient.post<ComplianceRule>("/console/rwa/compliance/rules", payload),

  complianceCheck: (payload: {
    credential_id: string;
    source_jurisdiction: string;
    target_jurisdiction: string;
  }) =>
    apiClient.post<ComplianceCheckResult>("/console/rwa/compliance/check", payload),

  // ── Governance ────────────────────────────────────────────────────────

  listGovernanceRecords: (params?: { jurisdiction?: string; record_type?: string; limit?: number }) =>
    apiClient.get<{ records: GovernanceRecord[]; total: number }>("/console/rwa/governance/records", params as Record<string, string | number>),

  verifyGovernanceChain: () =>
    apiClient.get<GovernanceChainVerification>("/console/rwa/governance/verify"),
};
