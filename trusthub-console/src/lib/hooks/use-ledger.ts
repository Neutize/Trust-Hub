"use client";

import { useQuery } from "@tanstack/react-query";
import { ledgerApi } from "../api/ledger";

export function useLedgerEntries(params?: { entry_type?: string; issuer_did?: string; subject_did?: string; limit?: number }) {
  return useQuery({
    queryKey: ["ledger", "entries", params],
    queryFn: () => ledgerApi.listEntries(params),
  });
}

export function useLedgerEntry(entryId: string) {
  return useQuery({
    queryKey: ["ledger", "entry", entryId],
    queryFn: () => ledgerApi.getEntry(entryId),
    enabled: !!entryId,
  });
}

export function useCredentials(params?: { subject_did?: string }) {
  return useQuery({
    queryKey: ["ledger", "credentials", params],
    queryFn: () => ledgerApi.listCredentials(params),
  });
}

export function useDelegations(params?: { delegate_did?: string }) {
  return useQuery({
    queryKey: ["ledger", "delegations", params],
    queryFn: () => ledgerApi.listDelegations(params),
  });
}

export function useTrustScore(did: string) {
  return useQuery({
    queryKey: ["ledger", "score", did],
    queryFn: () => ledgerApi.getScore(did),
    enabled: !!did,
  });
}

export function useLedgerVerify() {
  return useQuery({
    queryKey: ["ledger", "verify"],
    queryFn: () => ledgerApi.verify(),
    enabled: false,
  });
}

export function useMerkleRoot() {
  return useQuery({
    queryKey: ["ledger", "merkle-root"],
    queryFn: () => ledgerApi.getMerkleRoot(),
  });
}

export function useMerkleProof(entryId: string) {
  return useQuery({
    queryKey: ["ledger", "proof", entryId],
    queryFn: () => ledgerApi.getProof(entryId),
    enabled: !!entryId,
  });
}
