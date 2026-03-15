"use client";

import { useState } from "react";
import {
  useAPIKeys,
  useCreateAPIKey,
  useRevokeAPIKey,
  useSubscription,
  useUsage,
  usePricing,
} from "@/lib/hooks/use-billing";
import {
  Key,
  Plus,
  Trash2,
  Copy,
  Check,
  Shield,
  Zap,
  Building2,
  BarChart3,
  Clock,
  AlertTriangle,
} from "lucide-react";

const DEFAULT_ORG = "default";

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      onClick={() => {
        navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }}
      className="p-1 hover:bg-zinc-700 rounded"
    >
      {copied ? <Check className="w-4 h-4 text-green-400" /> : <Copy className="w-4 h-4 text-zinc-400" />}
    </button>
  );
}

function TierBadge({ tier }: { tier: string }) {
  const colors: Record<string, string> = {
    free: "bg-zinc-700 text-zinc-300",
    pro: "bg-blue-900/50 text-blue-300 border border-blue-700",
    enterprise: "bg-purple-900/50 text-purple-300 border border-purple-700",
  };
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-medium ${colors[tier] || colors.free}`}>
      {tier.toUpperCase()}
    </span>
  );
}

export default function BillingPage() {
  const [orgId, setOrgId] = useState(DEFAULT_ORG);
  const [newKeyName, setNewKeyName] = useState("");
  const [startTrial, setStartTrial] = useState(false);
  const [createdKey, setCreatedKey] = useState<string | null>(null);

  const { data: keysData, isLoading: keysLoading } = useAPIKeys(orgId);
  const { data: subscription } = useSubscription(orgId);
  const { data: usage } = useUsage(orgId);
  const { data: pricing } = usePricing();
  const createKey = useCreateAPIKey();
  const revokeKey = useRevokeAPIKey();

  const handleCreateKey = () => {
    createKey.mutate(
      { orgId, name: newKeyName || "Default", startTrial },
      {
        onSuccess: (data) => {
          setCreatedKey(data.api_key);
          setNewKeyName("");
        },
      }
    );
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-zinc-100">Billing & API Keys</h1>
        <p className="text-zinc-400 mt-1">Manage your subscription, API keys, and usage</p>
      </div>

      {/* Org Selector */}
      <div className="flex items-center gap-3">
        <label className="text-sm text-zinc-400">Organization:</label>
        <input
          type="text"
          value={orgId}
          onChange={(e) => setOrgId(e.target.value)}
          className="bg-zinc-800 border border-zinc-700 rounded px-3 py-1.5 text-sm text-zinc-200 w-48"
        />
      </div>

      {/* Current Plan */}
      {subscription && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
          <div className="flex items-center justify-between">
            <div>
              <div className="flex items-center gap-3">
                <Shield className="w-5 h-5 text-blue-400" />
                <h2 className="text-lg font-semibold text-zinc-100">Current Plan</h2>
                <TierBadge tier={subscription.tier} />
              </div>
              <p className="text-zinc-400 mt-1 text-sm">
                {subscription.tier === "free"
                  ? "30 req/min, 1,000 req/day, 25 DIDs"
                  : subscription.tier === "pro"
                    ? "120 req/min, 50,000 req/day, 500 DIDs"
                    : "600 req/min, 500,000 req/day, 10,000 DIDs"}
              </p>
            </div>
            {subscription.tier === "free" && (
              <a
                href="#pricing"
                className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-md text-sm font-medium"
              >
                Upgrade to Pro
              </a>
            )}
          </div>
          {subscription.subscription?.current_period_end && (
            <p className="text-xs text-zinc-500 mt-3">
              <Clock className="w-3 h-3 inline mr-1" />
              Current period ends: {new Date(subscription.subscription.current_period_end).toLocaleDateString()}
            </p>
          )}
        </div>
      )}

      {/* Usage Overview */}
      {usage && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
            <div className="flex items-center gap-2 text-zinc-400 text-sm mb-1">
              <BarChart3 className="w-4 h-4" />
              Total Requests
            </div>
            <p className="text-2xl font-bold text-zinc-100">{usage.totals.total_requests.toLocaleString()}</p>
            <p className="text-xs text-zinc-500">{usage.limits.requests_per_day.toLocaleString()}/day limit</p>
          </div>
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
            <div className="flex items-center gap-2 text-zinc-400 text-sm mb-1">
              <Zap className="w-4 h-4" />
              DIDs Created
            </div>
            <p className="text-2xl font-bold text-zinc-100">{usage.totals.total_dids_created}</p>
            <p className="text-xs text-zinc-500">{usage.limits.max_dids} max</p>
          </div>
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
            <div className="flex items-center gap-2 text-zinc-400 text-sm mb-1">
              <Building2 className="w-4 h-4" />
              Skills Registered
            </div>
            <p className="text-2xl font-bold text-zinc-100">{usage.totals.total_skills_registered}</p>
            <p className="text-xs text-zinc-500">{usage.limits.max_skills} max</p>
          </div>
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4">
            <div className="flex items-center gap-2 text-zinc-400 text-sm mb-1">
              <Clock className="w-4 h-4" />
              Rate Limit
            </div>
            <p className="text-2xl font-bold text-zinc-100">{usage.limits.requests_per_minute}</p>
            <p className="text-xs text-zinc-500">requests/minute</p>
          </div>
        </div>
      )}

      {/* API Keys */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Key className="w-5 h-5 text-yellow-400" />
            <h2 className="text-lg font-semibold text-zinc-100">API Keys</h2>
          </div>
        </div>

        {/* Created Key Banner */}
        {createdKey && (
          <div className="bg-green-900/30 border border-green-700 rounded-lg p-4 mb-4">
            <div className="flex items-center gap-2 mb-2">
              <AlertTriangle className="w-4 h-4 text-yellow-400" />
              <span className="text-sm font-medium text-green-300">
                API key created — copy it now, it won&apos;t be shown again!
              </span>
            </div>
            <div className="flex items-center gap-2 bg-zinc-900 rounded px-3 py-2">
              <code className="text-sm text-green-300 font-mono flex-1">{createdKey}</code>
              <CopyButton text={createdKey} />
            </div>
            <button
              onClick={() => setCreatedKey(null)}
              className="mt-2 text-xs text-zinc-400 hover:text-zinc-300"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Create New Key */}
        <div className="flex items-center gap-3 mb-4 pb-4 border-b border-zinc-800">
          <input
            type="text"
            placeholder="Key name (e.g. Production)"
            value={newKeyName}
            onChange={(e) => setNewKeyName(e.target.value)}
            className="bg-zinc-800 border border-zinc-700 rounded px-3 py-1.5 text-sm text-zinc-200 flex-1"
          />
          <label className="flex items-center gap-2 text-sm text-zinc-400">
            <input
              type="checkbox"
              checked={startTrial}
              onChange={(e) => setStartTrial(e.target.checked)}
              className="rounded"
            />
            Start 14-day Pro trial
          </label>
          <button
            onClick={handleCreateKey}
            disabled={createKey.isPending}
            className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 disabled:bg-zinc-700 text-white rounded text-sm font-medium flex items-center gap-1"
          >
            <Plus className="w-4 h-4" />
            Create Key
          </button>
        </div>

        {/* Key List */}
        {keysLoading ? (
          <div className="text-zinc-500 text-sm">Loading keys...</div>
        ) : keysData?.keys?.length ? (
          <div className="space-y-2">
            {keysData.keys.map((key) => (
              <div
                key={key.key_id}
                className={`flex items-center justify-between p-3 rounded border ${
                  key.revoked
                    ? "bg-zinc-900/50 border-zinc-800 opacity-50"
                    : "bg-zinc-800/50 border-zinc-700"
                }`}
              >
                <div className="flex items-center gap-3">
                  <Key className="w-4 h-4 text-zinc-500" />
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-zinc-200">{key.name}</span>
                      <TierBadge tier={key.tier} />
                      {key.revoked && (
                        <span className="text-xs text-red-400 bg-red-900/30 px-1.5 py-0.5 rounded">
                          Revoked
                        </span>
                      )}
                    </div>
                    <code className="text-xs text-zinc-500 font-mono">{key.key_prefix}</code>
                  </div>
                </div>
                <div className="flex items-center gap-3 text-xs text-zinc-500">
                  {key.trial_ends_at && (
                    <span>Trial ends: {new Date(key.trial_ends_at).toLocaleDateString()}</span>
                  )}
                  {key.last_used_at && (
                    <span>Last used: {new Date(key.last_used_at).toLocaleDateString()}</span>
                  )}
                  {!key.revoked && (
                    <button
                      onClick={() => revokeKey.mutate(key.key_id)}
                      className="p-1 hover:bg-red-900/30 rounded text-zinc-500 hover:text-red-400"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-zinc-500">No API keys yet. Create one to get started.</p>
        )}
      </div>

      {/* Pricing Table */}
      {pricing && (
        <div id="pricing">
          <h2 className="text-lg font-semibold text-zinc-100 mb-4">Plans & Pricing</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {Object.entries(pricing.tiers).map(([key, tier]) => (
              <div
                key={key}
                className={`bg-zinc-900 border rounded-lg p-6 ${
                  key === "pro" ? "border-blue-600 ring-1 ring-blue-600/50" : "border-zinc-800"
                }`}
              >
                <div className="mb-4">
                  <h3 className="text-lg font-bold text-zinc-100">{tier.name}</h3>
                  <p className="text-2xl font-bold text-zinc-100 mt-1">{tier.price}</p>
                  <p className="text-sm text-zinc-400 mt-1">{tier.description}</p>
                </div>
                <ul className="space-y-2 text-sm text-zinc-300">
                  <li>{tier.limits.requests_per_day.toLocaleString()} requests/day</li>
                  <li>{tier.limits.max_dids.toLocaleString()} DIDs</li>
                  <li>{tier.limits.max_skills.toLocaleString()} Skills</li>
                  <li>{tier.limits.max_orgs} Organizations</li>
                  {tier.limits.federation_enabled && <li>Federation</li>}
                  {tier.limits.adr_enabled && <li>ADR (Threat Detection)</li>}
                  {tier.limits.aarts_enabled && <li>AARTS (Runtime Safety)</li>}
                  {tier.limits.beacon_enabled && <li>Beacon (Threat Intel)</li>}
                  {tier.limits.priority_support && <li>Priority Support</li>}
                </ul>
                {key === "pro" && subscription?.tier === "free" && (
                  <p className="mt-4 text-xs text-blue-400">
                    {pricing.free_trial_days}-day free trial available
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
