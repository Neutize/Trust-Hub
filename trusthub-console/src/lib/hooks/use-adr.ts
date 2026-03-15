"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { adrApi } from "../api/adr";

export function useAdrStats() {
  return useQuery({
    queryKey: ["adr", "stats"],
    queryFn: () => adrApi.getStats(),
  });
}

export function useAlerts(params?: { identity_did?: string; limit?: number }) {
  return useQuery({
    queryKey: ["adr", "alerts", params],
    queryFn: () => adrApi.listAlerts(params),
  });
}

export function useProfile(identityDid: string) {
  return useQuery({
    queryKey: ["adr", "profile", identityDid],
    queryFn: () => adrApi.getProfile(identityDid),
    enabled: !!identityDid,
  });
}

export function useQuarantined() {
  return useQuery({
    queryKey: ["adr", "quarantine"],
    queryFn: () => adrApi.listQuarantined(),
  });
}

export function useQuarantineIdentity() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ identityDid, reason }: { identityDid: string; reason: string }) =>
      adrApi.quarantineIdentity(identityDid, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["adr"] });
    },
  });
}

export function useUnquarantineIdentity() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (identityDid: string) => adrApi.unquarantineIdentity(identityDid),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["adr"] });
    },
  });
}

export function useIncidents(params?: { identity_did?: string; limit?: number }) {
  return useQuery({
    queryKey: ["adr", "incidents", params],
    queryFn: () => adrApi.listIncidents(params),
  });
}

export function useResolveIncident() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ incidentId, notes, unquarantine }: {
      incidentId: string;
      notes?: string;
      unquarantine?: boolean;
    }) => adrApi.resolveIncident(incidentId, { notes, unquarantine }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["adr"] });
    },
  });
}
