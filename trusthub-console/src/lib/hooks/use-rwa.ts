"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { rwaApi } from "../api/rwa";

export function useJurisdictions(params?: { country_code?: string; limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "jurisdictions", params],
    queryFn: () => rwaApi.listJurisdictions(params),
  });
}

export function useRegisterJurisdiction() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { name: string; country_code: string; regulatory_framework: string; compliance_requirements?: string[] }) =>
      rwaApi.registerJurisdiction(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "jurisdictions"] }); },
  });
}

export function useEstablishTrust() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (jurisdictionId: string) => rwaApi.establishTrust(jurisdictionId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "jurisdictions"] }); },
  });
}

export function useRWACredentials(params?: { jurisdiction_id?: string; status?: string; limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "credentials", params],
    queryFn: () => rwaApi.listCredentials(params),
  });
}

export function useIssueCredential() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { property_id: string; jurisdiction_id: string; owner_did: string; property_type: string; valuation?: number; currency?: string }) =>
      rwaApi.issueCredential(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "credentials"] }); },
  });
}

export function useRWATokens(params?: { jurisdiction_id?: string; status?: string; limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "tokens", params],
    queryFn: () => rwaApi.listTokens(params),
  });
}

export function useTokenizeAsset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { credential_id: string; token_standard: string; valuation: number; currency: string }) =>
      rwaApi.tokenizeAsset(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "tokens"] }); },
  });
}

export function useTransfers() {
  return useQuery({
    queryKey: ["rwa", "transfers"],
    queryFn: () => rwaApi.listGovernanceRecords({ limit: 50 }),
  });
}

export function useRequestTransfer() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { token_id: string; to_did: string; to_jurisdiction: string }) =>
      rwaApi.requestTransfer(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa"] }); },
  });
}

export function useTransferProof(transferId: string) {
  return useQuery({
    queryKey: ["rwa", "transfer-proof", transferId],
    queryFn: () => rwaApi.getTransferProof(transferId),
    enabled: !!transferId,
  });
}

export function useGovernanceRecords(params?: { jurisdiction_id?: string; limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "governance", params],
    queryFn: () => rwaApi.listGovernanceRecords(params),
  });
}

export function useVerifyGovernanceChain(jurisdictionId: string) {
  return useQuery({
    queryKey: ["rwa", "governance", "verify", jurisdictionId],
    queryFn: () => rwaApi.verifyGovernanceChain(jurisdictionId),
    enabled: false,
  });
}

export function useRWASubscription() {
  return useQuery({
    queryKey: ["rwa", "subscription"],
    queryFn: () => rwaApi.getRWASubscription(),
  });
}

export function useComplianceRules(params?: { jurisdiction_id?: string }) {
  return useQuery({
    queryKey: ["rwa", "compliance-rules", params],
    queryFn: () => rwaApi.listComplianceRules(params),
  });
}

export function useAddComplianceRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { jurisdiction_id: string; name: string; description: string; rule_type: string; severity: "mandatory" | "advisory" }) =>
      rwaApi.addComplianceRule(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "compliance-rules"] }); },
  });
}
