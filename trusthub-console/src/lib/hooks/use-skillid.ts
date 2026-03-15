"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { skillIdApi } from "../api/skillid";

export function useSkills(params?: { category?: string; status?: string; limit?: number }) {
  return useQuery({
    queryKey: ["skillid", "skills", params],
    queryFn: () => skillIdApi.listSkills(params),
  });
}

export function useSkill(skillId: string) {
  return useQuery({
    queryKey: ["skillid", "skill", skillId],
    queryFn: () => skillIdApi.getSkill(skillId),
    enabled: !!skillId,
  });
}

export function useRegisterSkill() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { name: string; version: string; description: string; category: string; capabilities: string[]; owner_did: string }) =>
      skillIdApi.registerSkill(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["skillid"] }); },
  });
}

export function useVerifySkill() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (skillId: string) => skillIdApi.verifySkill(skillId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["skillid"] }); },
  });
}

export function useRevokeSkill() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (skillId: string) => skillIdApi.revokeSkill(skillId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["skillid"] }); },
  });
}
