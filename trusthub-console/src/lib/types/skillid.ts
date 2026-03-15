/** Fields returned by GET /skills (list) and embedded in detail fingerprint. */
export interface SkillFingerprint {
  skill_id: string;
  name: string;
  version: string;
  provider_did: string | null;
  registered_at: string;
  verified: boolean;
  trust_score: number;
}

/** Parameter inside a SkillDefinition. */
export interface SkillParameter {
  name: string;
  type: string;
  description?: string;
  required?: boolean;
  [key: string]: unknown;
}

/** Full definition returned in the detail endpoint. */
export interface SkillDefinition {
  name: string;
  version: string;
  description: string;
  parameters: SkillParameter[];
  return_type: string;
  provider_did: string | null;
  source_hash: string | null;
}

/** Shape of each item in the GET /skills list response. */
export interface SkillListEntry {
  skill_id: string;
  name: string;
  version: string;
  provider_did: string | null;
  registered_at: string;
  verified: boolean;
  trust_score: number;
  revoked: boolean;
}

/** Shape of GET /skills/{skill_id} detail response. */
export interface SkillDetailEntry {
  fingerprint: SkillFingerprint;
  definition: SkillDefinition;
  revoked: boolean;
}

/** Shape of GET /skills/by-name/{name} list items. */
export interface SkillByNameEntry {
  skill_id: string;
  name: string;
  version: string;
  revoked: boolean;
}

/** Payload for POST /skills (register) and POST /skills/verify. */
export interface RegisterSkillPayload {
  name: string;
  version: string;
  description?: string;
  parameters?: SkillParameter[];
  return_type?: string;
  provider_did?: string | null;
  source_hash?: string | null;
}

/** Response from POST /skills (register). */
export interface RegisterSkillResponse {
  skill_id: string;
  name: string;
  version: string;
  registered_at: string;
}

/** Response from POST /skills/verify. */
export interface VerifySkillResponse {
  verified: boolean;
  skill_id?: string;
  error?: string;
}

/** Response from POST /skills/{skill_id}/revoke. */
export interface RevokeSkillResponse {
  status: string;
  skill_id: string;
}
