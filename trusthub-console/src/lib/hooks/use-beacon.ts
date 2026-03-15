"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { beaconApi } from "../api/beacon";

export function useBeacons(params?: { severity?: string; status?: string; limit?: number }) {
  return useQuery({
    queryKey: ["beacon", "beacons", params],
    queryFn: () => beaconApi.listBeacons(params),
  });
}

export function usePublishBeacon() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { severity: string; alert_type: string; title: string; description: string; indicators: string[]; affected_systems: string[] }) =>
      beaconApi.publishBeacon(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["beacon"] }); },
  });
}

export function useBeaconSubscriptions(params?: { limit?: number }) {
  return useQuery({
    queryKey: ["beacon", "subscriptions", params],
    queryFn: () => beaconApi.listSubscriptions(params),
  });
}

export function useSubscribeBeacon() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { alert_types: string[]; min_severity: string }) =>
      beaconApi.subscribe(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["beacon", "subscriptions"] }); },
  });
}
