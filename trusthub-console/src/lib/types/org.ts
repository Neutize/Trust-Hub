export interface Organization {
  org_id: string;
  did_count: number;
}

export interface OrgStats {
  org_id: string;
  total_dids: number;
  credential_count: number;
  delegation_count: number;
}

export interface FederationConfig {
  org_id: string;
  trusted_orgs: string[];
  trust_mode: string;
  status: string;
}

export interface FederationConfigRequest {
  trusted_orgs: string[];
  trust_mode?: string;
}
