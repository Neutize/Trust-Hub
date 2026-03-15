import { apiClient } from "../api-client";
import type { ThreatAlert, BehaviorProfile, IncidentResponse } from "../types/adr";

export const adrApi = {
  listAlerts: (params?: { severity?: string; status?: string; limit?: number }) =>
    apiClient.get<{ alerts: ThreatAlert[]; total: number }>("/console/adr/alerts", params as Record<string, string | number>),

  getAlert: (alertId: string) =>
    apiClient.get<ThreatAlert>(`/console/adr/alerts/${alertId}`),

  listProfiles: (params?: { risk_level?: string; status?: string; limit?: number }) =>
    apiClient.get<{ profiles: BehaviorProfile[]; total: number }>("/console/adr/profiles", params as Record<string, string | number>),

  getProfile: (profileId: string) =>
    apiClient.get<BehaviorProfile>(`/console/adr/profiles/${profileId}`),

  quarantineAgent: (agentDid: string, reason: string) =>
    apiClient.post<IncidentResponse>("/console/adr/incidents", { agent_did: agentDid, action: "quarantine", reason }),

  resolveIncident: (incidentId: string) =>
    apiClient.post<IncidentResponse>(`/console/adr/incidents/${incidentId}/resolve`),
};
