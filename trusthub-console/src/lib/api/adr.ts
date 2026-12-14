import { apiClient } from "../api-client";
import type {
  AdrStats,
  ThreatAlert,
  MonitoredIdentity,
  QuarantinedIdentity,
  Incident,
  SlowMisuse,
} from "../types/adr";

export const adrApi = {
  getStats: () =>
    apiClient.get<AdrStats>("/console/adr/stats"),

  listAlerts: (params?: { identity_did?: string; limit?: number }) =>
    apiClient.get<{ alerts: ThreatAlert[]; total: number }>(
      "/console/adr/alerts",
      params as Record<string, string | number>,
    ),

  listIdentities: () =>
    apiClient.get<{ profiles: MonitoredIdentity[]; total: number }>(
      "/console/adr/profiles",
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

  unquarantineIdentity: (identityDid: string, wasAttack = false) =>
    apiClient.del<{ status: string; identity_did: string }>(
      `/console/adr/quarantine/${encodeURIComponent(identityDid)}?was_attack=${wasAttack}`,
    ),

  getSlowMisuse: () => apiClient.get<SlowMisuse>("/console/adr/slow-misuse"),
  setSlowMisuse: (mode: SlowMisuse["mode"]) =>
    apiClient.put<SlowMisuse>("/console/adr/slow-misuse", { mode }),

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
