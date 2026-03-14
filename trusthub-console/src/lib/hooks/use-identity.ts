"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { identityApi } from "../api/identity";
import type { CreateDIDPayload } from "../types/identity";

export function useDids(params?: { org?: string; entity_type?: string; limit?: number }) {
  return useQuery({
    queryKey: ["identity", "dids", params],
    queryFn: () => identityApi.listDids(params),
  });
}

export function useDid(did: string) {
  return useQuery({
    queryKey: ["identity", "did", did],
    queryFn: () => identityApi.getDid(did),
    enabled: !!did,
  });
}

export function useIdentityStats() {
  return useQuery({
    queryKey: ["identity", "stats"],
    queryFn: () => identityApi.getStats(),
  });
}

export function useCreateDid() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateDIDPayload) => identityApi.createDid(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["identity"] });
    },
  });
}

export function useDeactivateDid() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (did: string) => identityApi.deactivateDid(did),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["identity"] });
    },
  });
}
