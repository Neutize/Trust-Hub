"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  createAPIKey,
  listAPIKeys,
  revokeAPIKey,
  getSession,
  getSubscription,
  getUsage,
  getPricing,
} from "../api/billing";
import type { KeyScope } from "../types/billing";

export function useSession(refetchInterval: number | false = false) {
  return useQuery({
    queryKey: ["billing", "session"],
    queryFn: getSession,
    refetchInterval,
  });
}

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
    mutationFn: ({
      orgId,
      name,
      scope,
      identityDid,
    }: {
      orgId: string;
      name: string;
      scope: KeyScope;
      identityDid?: string;
    }) =>
      createAPIKey(orgId, name, scope, identityDid),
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
