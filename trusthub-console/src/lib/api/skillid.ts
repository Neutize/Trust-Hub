import { apiClient } from "../api-client";
import type { SkillRegistryEntry } from "../types/skillid";

export const skillIdApi = {
  listSkills: (params?: { category?: string; status?: string; limit?: number }) =>
    apiClient.get<{ skills: SkillRegistryEntry[]; total: number }>("/console/skillid/skills", params as Record<string, string | number>),

  registerSkill: (payload: { name: string; version: string; description: string; category: string; capabilities: string[]; owner_did: string }) =>
    apiClient.post<SkillRegistryEntry>("/console/skillid/skills", payload),

  getSkill: (skillId: string) =>
    apiClient.get<SkillRegistryEntry>(`/console/skillid/skills/${skillId}`),

  verifySkill: (skillId: string) =>
    apiClient.post<{ verified: boolean; skill_id: string; fingerprint_hash: string }>(`/console/skillid/skills/${skillId}/verify`),

  revokeSkill: (skillId: string) =>
    apiClient.post<{ status: string; skill_id: string }>(`/console/skillid/skills/${skillId}/revoke`),
};
