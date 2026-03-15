"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { rwaApi } from "../api/rwa";

// ── Subscription ──────────────────────────────────────────────────────────

export function useRWASubscription() {
  return useQuery({
    queryKey: ["rwa", "subscription"],
    queryFn: () => rwaApi.getRWASubscription(),
  });
}

// ── Jurisdictions ─────────────────────────────────────────────────────────

export function useJurisdictions(params?: { limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "jurisdictions", params],
    queryFn: () => rwaApi.listJurisdictions(params),
  });
}

export function useRegisterJurisdiction() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      jurisdiction_code: string;
      name: string;
      regulatory_body: string;
      regulatory_body_did: string;
      recognized_asset_types?: string[];
      required_credentials?: string[];
      aml_framework?: string;
    }) =>
      rwaApi.registerJurisdiction(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "jurisdictions"] }); },
  });
}

export function useEstablishTrust() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      source_jurisdiction: string;
      target_jurisdiction: string;
      trust_level?: "mutual" | "one-way" | "provisional";
      recognized_credentials?: string[];
    }) =>
      rwaApi.establishTrust(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "jurisdictions"] }); },
  });
}

// ── Credentials ───────────────────────────────────────────────────────────

export function useRWACredentials(params?: { jurisdiction?: string; subject_did?: string; limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "credentials", params],
    queryFn: () => rwaApi.listCredentials(params),
  });
}

export function useIssueCredential() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      issuer_did: string;
      subject_did: string;
      asset_type: string;
      jurisdiction: string;
      asset_identifier: string;
      asset_description?: string;
      valuation?: number;
      valuation_currency?: string;
    }) =>
      rwaApi.issueCredential(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "credentials"] }); },
  });
}

// ── Attestations ──────────────────────────────────────────────────────────

export function useRWAAttestations(params?: { jurisdiction?: string; subject_did?: string; limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "attestations", params],
    queryFn: () => rwaApi.listAttestations(params),
  });
}

export function useSubmitAttestation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      regulator_did: string;
      subject_did: string;
      credential_id: string;
      jurisdiction: string;
      attestation_type?: string;
      requirements_met?: string[];
    }) =>
      rwaApi.submitAttestation(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "attestations"] }); },
  });
}

// ── Tokens ────────────────────────────────────────────────────────────────

export function useRWATokens(params?: { owner_did?: string; jurisdiction?: string; limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "tokens", params],
    queryFn: () => rwaApi.listTokens(params),
  });
}

export function useTokenizeAsset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      owner_did: string;
      credential_id: string;
      token_standard?: string;
      chain_id?: string;
      contract_address?: string;
    }) =>
      rwaApi.tokenizeAsset(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "tokens"] }); },
  });
}

// ── Transfers ─────────────────────────────────────────────────────────────

export function useRequestTransfer() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      asset_credential_id: string;
      sender_did: string;
      receiver_did: string;
      source_jurisdiction: string;
      target_jurisdiction: string;
    }) =>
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

// ── Compliance ────────────────────────────────────────────────────────────

export function useComplianceRules(params?: { jurisdiction?: string; limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "compliance-rules", params],
    queryFn: () => rwaApi.listComplianceRules(params),
  });
}

export function useAddComplianceRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      jurisdiction: string;
      rule_type: string;
      description?: string;
      parameters?: Record<string, unknown>;
    }) =>
      rwaApi.addComplianceRule(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["rwa", "compliance-rules"] }); },
  });
}

export function useComplianceCheck() {
  return useMutation({
    mutationFn: (payload: {
      credential_id: string;
      source_jurisdiction: string;
      target_jurisdiction: string;
    }) =>
      rwaApi.complianceCheck(payload),
  });
}

// ── Governance ────────────────────────────────────────────────────────────

export function useGovernanceRecords(params?: { jurisdiction?: string; record_type?: string; limit?: number }) {
  return useQuery({
    queryKey: ["rwa", "governance", params],
    queryFn: () => rwaApi.listGovernanceRecords(params),
  });
}

export function useVerifyGovernanceChain() {
  return useQuery({
    queryKey: ["rwa", "governance", "verify"],
    queryFn: () => rwaApi.verifyGovernanceChain(),
    enabled: false,
  });
}
