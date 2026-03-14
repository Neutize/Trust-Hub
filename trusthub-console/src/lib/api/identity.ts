import { apiClient } from "../api-client";
import type { DIDListResponse, DIDDocument, CreateDIDPayload, DIDStats } from "../types/identity";

export const identityApi = {
  listDids: (params?: { org?: string; entity_type?: string; limit?: number }) =>
    apiClient.get<DIDListResponse>("/console/identity/dids", params as Record<string, string | number>),

  getDid: (did: string) =>
    apiClient.get<{ did: string; document: DIDDocument }>(`/console/identity/dids/${encodeURIComponent(did)}`),

  createDid: (payload: CreateDIDPayload) =>
    apiClient.post<{ did: string; entity_type: string; security_level: number }>("/console/identity/dids", payload),

  deactivateDid: (did: string) =>
    apiClient.put<{ status: string; did: string }>(`/console/identity/dids/${encodeURIComponent(did)}/deactivate`),

  getStats: () => apiClient.get<DIDStats>("/console/identity/stats"),
};
