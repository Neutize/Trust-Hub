import { apiClient } from "../api-client";
import type {
  AdrStats,
  ThreatAlert,
  BehaviorProfile,
  QuarantinedIdentity,
  Incident,
} from "../types/adr";

export const adrApi = {
  getStats: () =>
    apiClient.get<AdrStats>("/console/adr/stats"),

  listAlerts: (params?: { identity_did?: string; limit?: number }) =>
    apiClient.get<{ alerts: ThreatAlert[]; total: number }>(
      "/console/adr/alerts",
      params as Record<string, string | number>,
    ),

  getProfile: (identityDid: string) =>
    apiClient.get<BehaviorProfile>(
      `/console/adr/profile/${encodeURIComponent(identityDid)}`,
    ),

  listQuarantined: () =>
    apiClient.get<{ quarantined: QuarantinedIdentity[]; total: number }>(
      "/console/adr/quarantine",
    ),

  quarantineIdentity: (identityDid: string, reason: string) =>
    apiClient.post<{ status: string; identity_did: string }>(
      "/console/adr/quarantine",
      { identity_did: identityDid, reason },
    ),

  unquarantineIdentity: (identityDid: string) =>
    apiClient.delete<{ status: string; identity_did: string }>(
      `/console/adr/quarantine/${encodeURIComponent(identityDid)}`,
    ),

  listIncidents: (params?: { identity_did?: string; limit?: number }) =>
    apiClient.get<{ incidents: Incident[]; total: number }>(
      "/console/adr/incidents",
      params as Record<string, string | number>,
    ),

  resolveIncident: (
    incidentId: string,
    body: { notes?: string; unquarantine?: boolean } = {},
  ) =>
    apiClient.post<Incident>(
      `/console/adr/incidents/${encodeURIComponent(incidentId)}/resolve`,
      body,
    ),
};
