import { apiClient } from "../api-client";
import type {
  LedgerEntry, TrustScore, MerkleProof, LedgerVerifyResult,
  CredentialEntry, DelegationEntry,
} from "../types/ledger";

export const ledgerApi = {
  listEntries: (params?: { entry_type?: string; issuer_did?: string; subject_did?: string; limit?: number }) =>
    apiClient.get<{ entries: LedgerEntry[] }>("/console/ledger/entries", params as Record<string, string | number>),

  getEntry: (entryId: string) =>
    apiClient.get<{ entry: LedgerEntry }>(`/console/ledger/entries/${entryId}`),

  listCredentials: (params?: { subject_did?: string }) =>
    apiClient.get<{ credentials: CredentialEntry[] }>("/console/ledger/credentials", params as Record<string, string>),

  listDelegations: (params?: { delegate_did?: string }) =>
    apiClient.get<{ delegations: DelegationEntry[] }>("/console/ledger/delegations", params as Record<string, string>),

  getScore: (did: string) =>
    apiClient.get<TrustScore>(`/console/ledger/scores/${encodeURIComponent(did)}`),

  verify: () => apiClient.get<LedgerVerifyResult>("/console/ledger/verify"),

  getMerkleRoot: () => apiClient.get<{ merkle_root: string; entry_count: number }>("/console/ledger/merkle-root"),

  getProof: (entryId: string) =>
    apiClient.get<MerkleProof>(`/console/ledger/proof/${entryId}`),
};
