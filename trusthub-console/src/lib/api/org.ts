import { apiClient } from "../api-client";
import type { Organization, OrgStats, FederationConfig, FederationConfigRequest } from "../types/org";

export const orgApi = {
  listOrgs: () =>
    apiClient.get<{ organizations: Organization[] }>("/console/org"),

  listOrgDids: (orgId: string, limit = 100) =>
    apiClient.get<{ org_id: string; dids: { did: string }[]; total: number }>(`/console/org/${orgId}/dids`, { limit }),

  getOrgStats: (orgId: string) =>
    apiClient.get<OrgStats>(`/console/org/${orgId}/stats`),

  getFederationConfig: (orgId: string) =>
    apiClient.get<FederationConfig>(`/console/org/${orgId}/federation`),

  setFederationConfig: (orgId: string, config: FederationConfigRequest) =>
    apiClient.put<{ status: string; org_id: string }>(`/console/org/${orgId}/federation`, config),
};
