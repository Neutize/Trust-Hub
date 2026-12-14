/** "check" keys are for agents: they can ask for a decision and report events, nothing else. */
export type KeyScope = "full" | "check" | "record";

export interface APIKey {
  key_id: string;
  key_prefix: string;
  org_id: string;
  tier: string;
  name: string;
  scope: KeyScope;
  identity_did: string | null;
  created_at: string;
  last_used_at: string | null;
  revoked: boolean;
  trial_ends_at: string | null;
}

export interface CreateKeyResponse {
  api_key: string;
  key_id: string;
  key_prefix: string;
  org_id: string;
  tier: string;
  name: string;
  scope: KeyScope;
  identity_did: string | null;
  created_at: string;
  trial_ends_at: string | null;
  warning: string;
}

export interface TierLimits {
  requests_per_minute: number;
  requests_per_day: number;
  max_dids: number;
  max_orgs: number;
  max_skills: number;
  federation_enabled: boolean;
  adr_enabled: boolean;
  aarts_enabled: boolean;
  beacon_enabled: boolean;
  audit_export_enabled: boolean;
  priority_support: boolean;
}

export interface SubscriptionInfo {
  org_id: string;
  tier: string;
  status: string;
  limits: TierLimits;
  subscription: {
    stripe_subscription_id: string | null;
    stripe_customer_id: string | null;
    current_period_start: string | null;
    current_period_end: string | null;
    cancel_at_period_end: boolean;
  } | null;
}

export interface UsageRecord {
  date: string;
  request_count: number;
  dids_created: number;
  skills_registered: number;
}

export interface UsageData {
  org_id: string;
  tier: string;
  limits: {
    requests_per_day: number;
    requests_per_minute: number;
    max_dids: number;
    max_skills: number;
  };
  totals: {
    total_requests: number;
    total_dids_created: number;
    total_skills_registered: number;
  };
  daily_usage: UsageRecord[];
}

export interface SessionInfo {
  org_id: string;
  tier: string;
  subscription_status: string | null;
  stripe_customer_id: string | null;
  trial_available: boolean;
  trial_ends_at: string | null;
  persistent_storage: boolean;
}

export interface PricingTier {
  name: string;
  price: string;
  price_monthly: number | null;
  description: string;
  limits: TierLimits;
}

export interface PricingData {
  free_trial_days: number;
  tiers: {
    free: PricingTier;
    pro: PricingTier;
    enterprise: PricingTier;
  };
}
