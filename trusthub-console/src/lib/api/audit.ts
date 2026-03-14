import { apiClient } from "../api-client";
import type { AuditEntry, AuditStats, AuditVerifyResult } from "../types/audit";

export const auditApi = {
  listEntries: (params?: { agent_did?: string; action?: string; result?: string; limit?: number }) =>
    apiClient.get<{ entries: AuditEntry[] }>("/console/audit/entries", params as Record<string, string | number>),

  getEntry: (entryId: string) =>
    apiClient.get<{ entry: AuditEntry }>(`/console/audit/entries/${entryId}`),

  verify: () => apiClient.get<AuditVerifyResult>("/console/audit/verify"),

  getStats: () => apiClient.get<AuditStats>("/console/audit/stats"),

  exportEntries: () => apiClient.get<{ entries: AuditEntry[] }>("/console/audit/export"),
};
