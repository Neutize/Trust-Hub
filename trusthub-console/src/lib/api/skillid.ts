import { apiClient } from "../api-client";
import type {
  SkillListEntry,
  SkillDetailEntry,
  SkillByNameEntry,
  RegisterSkillPayload,
  RegisterSkillResponse,
  VerifySkillResponse,
  RevokeSkillResponse,
} from "../types/skillid";

export const skillIdApi = {
  /** GET /console/skillid/skills?include_revoked= */
  listSkills: (params?: { include_revoked?: boolean }) =>
    apiClient.get<{ skills: SkillListEntry[]; total: number }>(
      "/console/skillid/skills",
      params as Record<string, string | number>,
    ),

  /** POST /console/skillid/skills */
  registerSkill: (payload: RegisterSkillPayload) =>
    apiClient.post<RegisterSkillResponse>("/console/skillid/skills", payload),

  /** GET /console/skillid/skills/{skillId} */
  getSkill: (skillId: string) =>
    apiClient.get<SkillDetailEntry>(`/console/skillid/skills/${skillId}`),

  /** GET /console/skillid/skills/by-name/{name} */
  lookupByName: (name: string) =>
    apiClient.get<{ skills: SkillByNameEntry[]; total: number }>(
      `/console/skillid/skills/by-name/${encodeURIComponent(name)}`,
    ),

  /** POST /console/skillid/skills/verify  (body = full skill definition) */
  verifySkill: (payload: RegisterSkillPayload) =>
    apiClient.post<VerifySkillResponse>("/console/skillid/skills/verify", payload),

  /** POST /console/skillid/skills/{skillId}/revoke  (body = { reason }) */
  revokeSkill: (skillId: string, reason: string) =>
    apiClient.post<RevokeSkillResponse>(
      `/console/skillid/skills/${skillId}/revoke`,
      { reason },
    ),
};
