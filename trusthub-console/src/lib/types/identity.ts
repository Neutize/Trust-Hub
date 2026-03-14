export interface DIDListItem {
  did: string;
  entity_type?: string;
  security_level?: number;
  capabilities?: string[];
}

export interface DIDListResponse {
  dids: DIDListItem[];
  total: number;
}

export interface DIDDocument {
  id: string;
  "@context"?: string[];
  controller?: string;
  verification_method?: VerificationMethod[];
  authentication?: string[];
  assertion_method?: string[];
  trust_hub?: {
    org: string;
    entity_type: string;
    security_level: number;
    capabilities: string[];
  };
  proof?: Record<string, unknown>;
}

export interface VerificationMethod {
  id: string;
  type: string;
  controller: string;
  public_key_multibase?: string;
}

export interface CreateDIDPayload {
  org: string;
  entity_type?: string;
  capabilities?: string[];
  security_level?: number;
}

export interface DIDStats {
  total: number;
  by_org: Record<string, number>;
}
