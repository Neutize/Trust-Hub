import { apiClient } from "../api-client";
import type { AARTSPolicy, AARTSCheckRequest, AARTSCheckResponse, CreatePolicyPayload } from "../types/aarts";

export const aartsApi = {
  listPolicies: () =>
    apiClient.get<{ policies: AARTSPolicy[]; total: number }>("/console/aarts/policies"),

  createPolicy: (payload: CreatePolicyPayload) =>
    apiClient.post<{ status: string; policy_id: string; name: string }>("/console/aarts/policies", payload),

  deletePolicy: (policyId: string) =>
    apiClient.delete<{ status: string; policy_id: string }>(`/console/aarts/policies/${policyId}`),

  checkRequest: (payload: AARTSCheckRequest) =>
    apiClient.post<AARTSCheckResponse>("/console/aarts/check", payload),
};
