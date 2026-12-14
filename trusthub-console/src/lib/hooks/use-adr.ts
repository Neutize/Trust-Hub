"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { adrApi } from "../api/adr";
import type { SlowMisuse } from "../types/adr";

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

export function useMonitoredIdentities() {
  return useQuery({
    queryKey: ["adr", "profiles"],
    queryFn: () => adrApi.listIdentities(),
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
    mutationFn: ({ identityDid, wasAttack }: { identityDid: string; wasAttack: boolean }) =>
      adrApi.unquarantineIdentity(identityDid, wasAttack),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["adr"] });
    },
  });
}

export function useSlowMisuse() {
  return useQuery({ queryKey: ["adr", "slow-misuse"], queryFn: () => adrApi.getSlowMisuse() });
}

export function useSetSlowMisuse() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (mode: SlowMisuse["mode"]) => adrApi.setSlowMisuse(mode),
    onSuccess: (data) => qc.setQueryData(["adr", "slow-misuse"], data),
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
