"use client";

import { useQuery } from "@tanstack/react-query";
import { auditApi } from "../api/audit";

export function useAuditEntries(params?: { agent_did?: string; action?: string; result?: string; limit?: number }) {
  return useQuery({
    queryKey: ["audit", "entries", params],
    queryFn: () => auditApi.listEntries(params),
  });
}

export function useAuditEntry(entryId: string) {
  return useQuery({
    queryKey: ["audit", "entry", entryId],
    queryFn: () => auditApi.getEntry(entryId),
    enabled: !!entryId,
  });
}

export function useAuditVerify() {
  return useQuery({
    queryKey: ["audit", "verify"],
    queryFn: () => auditApi.verify(),
    enabled: false,
  });
}

export function useAuditStats() {
  return useQuery({
    queryKey: ["audit", "stats"],
    queryFn: () => auditApi.getStats(),
  });
}
