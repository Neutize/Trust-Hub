export interface ThreatBeacon {
  beacon_id: string;
  alert_type: string;
  severity: string;
  source_org: string;
  source_did: string;
  subject_did?: string | null;
  subject_skill_id?: string | null;
  title: string;
  description: string;
  indicators: string[];
  signature: string;
  signature_algorithm: string;
  published_at: string;
  expires_at?: string | null;
  federation_ids: string[];
}
