"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  createAPIKey,
  listAPIKeys,
  revokeAPIKey,
  getSubscription,
  getUsage,
  getPricing,
  getBillingStats,
} from "../api/billing";

export function useAPIKeys(orgId: string) {
  return useQuery({
    queryKey: ["billing", "keys", orgId],
    queryFn: () => listAPIKeys(orgId),
    enabled: !!orgId,
  });
}

export function useCreateAPIKey() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ orgId, name, startTrial }: { orgId: string; name: string; startTrial?: boolean }) =>
      createAPIKey(orgId, name, startTrial),
    onSuccess: (_, variables) => {
      qc.invalidateQueries({ queryKey: ["billing", "keys", variables.orgId] });
    },
  });
}

export function useRevokeAPIKey() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (keyId: string) => revokeAPIKey(keyId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["billing"] });
    },
  });
}

export function useSubscription(orgId: string) {
  return useQuery({
    queryKey: ["billing", "subscription", orgId],
    queryFn: () => getSubscription(orgId),
    enabled: !!orgId,
  });
}

export function useUsage(orgId: string, days: number = 30) {
  return useQuery({
    queryKey: ["billing", "usage", orgId, days],
    queryFn: () => getUsage(orgId, days),
    enabled: !!orgId,
  });
}

export function usePricing() {
  return useQuery({
    queryKey: ["billing", "pricing"],
    queryFn: getPricing,
  });
}

export function useBillingStats() {
  return useQuery({
    queryKey: ["billing", "stats"],
    queryFn: getBillingStats,
  });
}
