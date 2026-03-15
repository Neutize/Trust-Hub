"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { aartsApi } from "../api/aarts";
import type { AARTSCheckRequest, CreatePolicyPayload } from "../types/aarts";

export function usePolicies() {
  return useQuery({
    queryKey: ["aarts", "policies"],
    queryFn: () => aartsApi.listPolicies(),
  });
}

export function useCreatePolicy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreatePolicyPayload) => aartsApi.createPolicy(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["aarts", "policies"] }); },
  });
}

export function useDeletePolicy() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (policyId: string) => aartsApi.deletePolicy(policyId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["aarts", "policies"] }); },
  });
}

export function useCheckRequest() {
  return useMutation({
    mutationFn: (payload: AARTSCheckRequest) => aartsApi.checkRequest(payload),
  });
}
