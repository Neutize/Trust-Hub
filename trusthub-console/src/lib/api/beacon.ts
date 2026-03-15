import { apiClient } from "../api-client";
import type { ThreatBeacon, BeaconSubscription } from "../types/beacon";

export const beaconApi = {
  listBeacons: (params?: { severity?: string; status?: string; limit?: number }) =>
    apiClient.get<{ beacons: ThreatBeacon[]; total: number }>("/console/beacon/beacons", params as Record<string, string | number>),

  publishBeacon: (payload: { severity: string; alert_type: string; title: string; description: string; indicators: string[]; affected_systems: string[] }) =>
    apiClient.post<ThreatBeacon>("/console/beacon/beacons", payload),

  listSubscriptions: (params?: { limit?: number }) =>
    apiClient.get<{ subscriptions: BeaconSubscription[]; total: number }>("/console/beacon/subscriptions", params as Record<string, string | number>),

  subscribe: (payload: { alert_types: string[]; min_severity: string }) =>
    apiClient.post<BeaconSubscription>("/console/beacon/subscriptions", payload),
};
