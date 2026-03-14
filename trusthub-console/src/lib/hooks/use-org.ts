"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { orgApi } from "../api/org";
import type { FederationConfigRequest } from "../types/org";

export function useOrgs() {
  return useQuery({
    queryKey: ["org", "list"],
    queryFn: () => orgApi.listOrgs(),
  });
}

export function useOrgDids(orgId: string) {
  return useQuery({
    queryKey: ["org", "dids", orgId],
    queryFn: () => orgApi.listOrgDids(orgId),
    enabled: !!orgId,
  });
}

export function useOrgStats(orgId: string) {
  return useQuery({
    queryKey: ["org", "stats", orgId],
    queryFn: () => orgApi.getOrgStats(orgId),
    enabled: !!orgId,
  });
}

export function useFederationConfig(orgId: string) {
  return useQuery({
    queryKey: ["org", "federation", orgId],
    queryFn: () => orgApi.getFederationConfig(orgId),
    enabled: !!orgId,
  });
}

export function useSetFederationConfig() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ orgId, config }: { orgId: string; config: FederationConfigRequest }) =>
      orgApi.setFederationConfig(orgId, config),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["org"] }),
  });
}
