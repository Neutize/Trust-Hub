import { apiClient } from "../api-client";
import type { Approval, DecisionEntry } from "../types/approvals";

export const DECISIONS_EXPORT = "/api/gateway/console/aarts/decisions/export";

export const approvalsApi = {
  list: () =>
    apiClient.get<{ waiting: Approval[]; answered: Approval[] }>("/console/aarts/approvals", { limit: 20 }),
  answer: (id: string, person: string, approve: boolean) =>
    apiClient.post<Approval>(`/console/aarts/approvals/${encodeURIComponent(id)}`, { person, approve }),
  decisions: (before?: number) =>
    apiClient.get<{ entries: DecisionEntry[] }>("/console/aarts/decisions", { limit: 25, before }),
  receipt: () => apiClient.get<{ n: number }>("/console/aarts/decisions/receipt"),
};
