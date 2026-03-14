"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { policyApi } from "../api/policy";
import type { AddRuleRequest, AddRoleRequest, AddBindingRequest, PolicyTestRequest } from "../types/policy";

export function useRules() {
  return useQuery({ queryKey: ["policy", "rules"], queryFn: () => policyApi.listRules() });
}

export function useRoles() {
  return useQuery({ queryKey: ["policy", "roles"], queryFn: () => policyApi.listRoles() });
}

export function useBindings() {
  return useQuery({ queryKey: ["policy", "bindings"], queryFn: () => policyApi.listBindings() });
}

export function useAddRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (rule: AddRuleRequest) => policyApi.addRule(rule),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["policy"] }),
  });
}

export function useDeleteRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => policyApi.deleteRule(name),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["policy"] }),
  });
}

export function useAddRole() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (role: AddRoleRequest) => policyApi.addRole(role),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["policy"] }),
  });
}

export function useDeleteRole() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => policyApi.deleteRole(name),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["policy"] }),
  });
}

export function useAddBinding() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (binding: AddBindingRequest) => policyApi.addBinding(binding),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["policy"] }),
  });
}

export function useTestPolicy() {
  return useMutation({
    mutationFn: (req: PolicyTestRequest) => policyApi.testPolicy(req),
  });
}

export function usePolicyExport() {
  return useQuery({ queryKey: ["policy", "export"], queryFn: () => policyApi.exportPolicy(), enabled: false });
}
