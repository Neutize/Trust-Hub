import { apiClient } from "../api-client";
import type { ThreatBeacon } from "../types/beacon";

export const beaconApi = {
  listBeacons: (params?: { severity?: string; alert_type?: string; limit?: number }) =>
    apiClient.get<{ beacons: ThreatBeacon[]; total: number }>("/console/beacon/alerts", params as Record<string, string | number>),

  getBeacon: (id: string) =>
    apiClient.get<ThreatBeacon>(`/console/beacon/alerts/${id}`),

  publishBeacon: (payload: { severity: string; alert_type: string; title: string; description: string; source_org?: string; indicators?: string[]; affected_dids?: string[] }) =>
    apiClient.post<ThreatBeacon>("/console/beacon/alerts", payload),

  getStats: () =>
    apiClient.get<{ total: number; by_severity: Record<string, number>; by_type: Record<string, number> }>("/console/beacon/stats"),

  getBySubject: (did: string) =>
    apiClient.get<{ beacons: ThreatBeacon[]; total: number }>(`/console/beacon/subject/${did}`),
};
