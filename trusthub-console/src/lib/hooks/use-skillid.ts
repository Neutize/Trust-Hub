"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { skillIdApi } from "../api/skillid";
import type { RegisterSkillPayload } from "../types/skillid";

export function useSkills(params?: { include_revoked?: boolean }) {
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

export function useLookupByName(name: string) {
  return useQuery({
    queryKey: ["skillid", "by-name", name],
    queryFn: () => skillIdApi.lookupByName(name),
    enabled: !!name,
  });
}

export function useRegisterSkill() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: RegisterSkillPayload) =>
      skillIdApi.registerSkill(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["skillid"] });
    },
  });
}

export function useVerifySkill() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: RegisterSkillPayload) =>
      skillIdApi.verifySkill(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["skillid"] });
    },
  });
}

export function useRevokeSkill() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ skillId, reason }: { skillId: string; reason: string }) =>
      skillIdApi.revokeSkill(skillId, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["skillid"] });
    },
  });
}
