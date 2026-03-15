"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { beaconApi } from "../api/beacon";

export function useBeacons(params?: { severity?: string; alert_type?: string; limit?: number }) {
  return useQuery({
    queryKey: ["beacon", "alerts", params],
    queryFn: () => beaconApi.listBeacons(params),
  });
}

export function useBeaconStats() {
  return useQuery({
    queryKey: ["beacon", "stats"],
    queryFn: () => beaconApi.getStats(),
  });
}

export function usePublishBeacon() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { severity: string; alert_type: string; title: string; description: string; source_org?: string; indicators?: string[]; affected_dids?: string[] }) =>
      beaconApi.publishBeacon(payload),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["beacon"] }); },
  });
}
