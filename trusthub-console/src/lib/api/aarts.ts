import { apiClient } from "../api-client";
import type { AARTSPolicy, AARTSRequest, AARTSResponse, SecurityEngineStatus } from "../types/aarts";

export const aartsApi = {
  listPolicies: (params?: { policy_type?: string; limit?: number }) =>
    apiClient.get<{ policies: AARTSPolicy[]; total: number }>("/console/aarts/policies", params as Record<string, string | number>),

  createPolicy: (payload: { name: string; description: string; policy_type: string; rules: Record<string, unknown>; priority?: number }) =>
    apiClient.post<AARTSPolicy>("/console/aarts/policies", payload),

  evaluateRequest: (payload: AARTSRequest) =>
    apiClient.post<AARTSResponse>("/console/aarts/evaluate", payload),

  getSecurityStatus: () =>
    apiClient.get<SecurityEngineStatus>("/console/aarts/status"),
};
