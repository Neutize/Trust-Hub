"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { adrApi } from "../api/adr";

export function useAlerts(params?: { severity?: string; status?: string; limit?: number }) {
  return useQuery({
    queryKey: ["adr", "alerts", params],
    queryFn: () => adrApi.listAlerts(params),
  });
}

export function useAlert(alertId: string) {
  return useQuery({
    queryKey: ["adr", "alert", alertId],
    queryFn: () => adrApi.getAlert(alertId),
    enabled: !!alertId,
  });
}

export function useProfiles(params?: { risk_level?: string; status?: string; limit?: number }) {
  return useQuery({
    queryKey: ["adr", "profiles", params],
    queryFn: () => adrApi.listProfiles(params),
  });
}

export function useProfile(profileId: string) {
  return useQuery({
    queryKey: ["adr", "profile", profileId],
    queryFn: () => adrApi.getProfile(profileId),
    enabled: !!profileId,
  });
}

export function useQuarantineAgent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ agentDid, reason }: { agentDid: string; reason: string }) =>
      adrApi.quarantineAgent(agentDid, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["adr"] });
    },
  });
}

export function useResolveIncident() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (incidentId: string) => adrApi.resolveIncident(incidentId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["adr"] });
    },
  });
}
