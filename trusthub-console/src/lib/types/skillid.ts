export interface SkillDefinition {
  skill_id: string;
  name: string;
  version: string;
  description: string;
  category: string;
  capabilities: string[];
  input_schema?: Record<string, unknown>;
  output_schema?: Record<string, unknown>;
}

export interface SkillFingerprint {
  fingerprint_id: string;
  skill_id: string;
  hash: string;
  algorithm: string;
  signature?: string;
  signer_did?: string;
  created_at: string;
}

export interface SkillRegistryEntry {
  registry_id: string;
  skill_id: string;
  owner_did: string;
  name: string;
  version: string;
  description: string;
  category: string;
  capabilities: string[];
  fingerprint: SkillFingerprint;
  status: "active" | "deprecated" | "revoked";
  verified: boolean;
  registered_at: string;
  updated_at: string;
}
