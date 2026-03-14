export interface LedgerEntry {
  entry_id: string;
  entry_type: string;
  timestamp: string;
  issuer_did: string;
  subject_did: string;
  payload_hash: string;
  entry_hash: string;
  sequence: number;
  payload?: unknown;
  previous_hash?: string;
  signature?: string;
}

export interface TrustScore {
  score_id: string;
  subject_did: string;
  score: number;
  components: Record<string, number>;
  computed_from: string[];
  computed_at: string;
}

export interface MerkleProof {
  leaf_hash: string;
  proof_hashes: string[];
  directions: string[];
  root_hash: string;
  leaf_index: number;
  tree_size: number;
}

export interface LedgerVerifyResult {
  valid: boolean;
  entries_checked: number;
  errors: string[];
}

export interface CredentialEntry {
  entry_id: string;
  entry_type: string;
  timestamp: string;
  issuer_did: string;
  subject_did: string;
  payload?: Record<string, unknown>;
}

export interface DelegationEntry {
  entry_id: string;
  entry_type: string;
  timestamp: string;
  issuer_did: string;
  subject_did: string;
  payload?: Record<string, unknown>;
}
