"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { aartsApi } from "../api/aarts";
import type { AARTSRequest } from "../types/aarts";

export function usePolicies(params?: { policy_type?: string; limit?: number }) {
  return useQuery({
    queryKey: ["aarts", "policies", params],
    queryFn: () => aartsApi.listPolicies(params),
  });
}

export function useCreatePolicy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { name: string; description: string; policy_type: string; rules: Record<string, unknown>; priority?: number }) =>
      aartsApi.createPolicy(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["aarts", "policies"] }); },
  });
}

export function useEvaluateRequest() {
  return useMutation({
    mutationFn: (payload: AARTSRequest) => aartsApi.evaluateRequest(payload),
  });
}

export function useSecurityStatus() {
  return useQuery({
    queryKey: ["aarts", "status"],
    queryFn: () => aartsApi.getSecurityStatus(),
  });
}
