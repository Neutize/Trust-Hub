import { apiClient } from "../api-client";
import type {
  JurisdictionConfig, PropertyCredential, RegulatoryAttestation,
  RWAToken, TransferDecision, ComplianceProof, ComplianceRule,
  GovernanceRecord, RWASubscription,
} from "../types/rwa";

export const rwaApi = {
  listJurisdictions: (params?: { country_code?: string; limit?: number }) =>
    apiClient.get<{ jurisdictions: JurisdictionConfig[]; total: number }>("/console/rwa/jurisdictions", params as Record<string, string | number>),

  registerJurisdiction: (payload: { name: string; country_code: string; regulatory_framework: string; compliance_requirements?: string[] }) =>
    apiClient.post<JurisdictionConfig>("/console/rwa/jurisdictions", payload),

  establishTrust: (jurisdictionId: string) =>
    apiClient.post<{ status: string; jurisdiction_id: string }>(`/console/rwa/jurisdictions/${jurisdictionId}/establish-trust`),

  listCredentials: (params?: { jurisdiction_id?: string; status?: string; limit?: number }) =>
    apiClient.get<{ credentials: PropertyCredential[]; total: number }>("/console/rwa/credentials", params as Record<string, string | number>),

  issueCredential: (payload: { property_id: string; jurisdiction_id: string; owner_did: string; property_type: string; valuation?: number; currency?: string }) =>
    apiClient.post<PropertyCredential>("/console/rwa/credentials", payload),

  listAttestations: (params?: { jurisdiction_id?: string; limit?: number }) =>
    apiClient.get<{ attestations: RegulatoryAttestation[]; total: number }>("/console/rwa/attestations", params as Record<string, string | number>),

  submitAttestation: (payload: { jurisdiction_id: string; subject_did: string; attestation_type: string; evidence_hash?: string }) =>
    apiClient.post<RegulatoryAttestation>("/console/rwa/attestations", payload),

  listTokens: (params?: { jurisdiction_id?: string; status?: string; limit?: number }) =>
    apiClient.get<{ tokens: RWAToken[]; total: number }>("/console/rwa/tokens", params as Record<string, string | number>),

  tokenizeAsset: (payload: { credential_id: string; token_standard: string; valuation: number; currency: string }) =>
    apiClient.post<RWAToken>("/console/rwa/tokens", payload),

  requestTransfer: (payload: { token_id: string; to_did: string; to_jurisdiction: string }) =>
    apiClient.post<TransferDecision>("/console/rwa/transfers", payload),

  getTransferProof: (transferId: string) =>
    apiClient.get<ComplianceProof>(`/console/rwa/transfers/${transferId}/proof`),

  listGovernanceRecords: (params?: { jurisdiction_id?: string; limit?: number }) =>
    apiClient.get<{ records: GovernanceRecord[]; total: number }>("/console/rwa/governance", params as Record<string, string | number>),

  verifyGovernanceChain: (jurisdictionId: string) =>
    apiClient.get<{ valid: boolean; records_checked: number }>(`/console/rwa/governance/${jurisdictionId}/verify`),

  getRWASubscription: () =>
    apiClient.get<RWASubscription>("/console/rwa/subscription"),

  listComplianceRules: (params?: { jurisdiction_id?: string }) =>
    apiClient.get<{ rules: ComplianceRule[] }>("/console/rwa/compliance-rules", params as Record<string, string>),

  addComplianceRule: (payload: { jurisdiction_id: string; name: string; description: string; rule_type: string; severity: "mandatory" | "advisory" }) =>
    apiClient.post<ComplianceRule>("/console/rwa/compliance-rules", payload),
};
