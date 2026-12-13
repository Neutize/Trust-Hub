import { apiClient } from "../api-client";
import type {
  APIKey,
  CreateKeyResponse,
  KeyScope,
  SessionInfo,
  SubscriptionInfo,
  UsageData,
  PricingData,
} from "../types/billing";

export async function getSession(): Promise<SessionInfo> {
  return apiClient.get("/console/billing/session");
}

export async function createAPIKey(
  orgId: string,
  name: string = "Default",
  scope: KeyScope = "full",
  identityDid?: string
): Promise<CreateKeyResponse> {
  return apiClient.post("/console/billing/keys", {
    org_id: orgId,
    name,
    scope,
    identity_did: identityDid,
  });
}

export async function listAPIKeys(orgId: string): Promise<{ keys: APIKey[]; total: number }> {
  return apiClient.get(`/console/billing/keys?org_id=${encodeURIComponent(orgId)}`);
}

export async function revokeAPIKey(keyId: string): Promise<{ status: string }> {
  return apiClient.del(`/console/billing/keys/${keyId}`);
}

export async function getSubscription(orgId: string): Promise<SubscriptionInfo> {
  return apiClient.get(`/console/billing/subscription/${encodeURIComponent(orgId)}`);
}

export async function getUsage(orgId: string, days: number = 30): Promise<UsageData> {
  return apiClient.get(`/console/billing/usage/${encodeURIComponent(orgId)}?days=${days}`);
}

export async function getPricing(): Promise<PricingData> {
  return apiClient.get("/console/billing/pricing");
}

