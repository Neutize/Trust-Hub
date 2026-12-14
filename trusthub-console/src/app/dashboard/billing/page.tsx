"use client";

import { useEffect, useState } from "react";
import { BarChart3, Building2, Check, Clock, Copy, Key, Plus, Trash2, Zap } from "lucide-react";
import { StatCard } from "@/components/shared/stat-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import {
  useAPIKeys,
  useCreateAPIKey,
  usePricing,
  useRevokeAPIKey,
  useSession,
  useSubscription,
  useUsage,
} from "@/lib/hooks/use-billing";
import { CONTACT_EMAIL, SALES_URL } from "@/lib/contact";
import type { KeyScope } from "@/lib/types/billing";

const PAID_STATUSES = ["active", "trialing", "past_due"];

/** Ask our server for a Stripe page and go there. Throws the message to show on failure. */
async function openStripe(path: string, field: "checkoutUrl" | "portalUrl") {
  const res = await fetch(path, { method: "POST" });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || !data[field]) {
    throw new Error(data.error || "We could not open the payment page. Try again.");
  }
  window.location.assign(data[field]);
}

const formatDay = (iso: string) => new Date(iso).toLocaleDateString();

export default function BillingPage() {
  const [checkout, setCheckout] = useState<string | null>(null);
  useEffect(() => {
    setCheckout(new URLSearchParams(window.location.search).get("checkout"));
  }, []);

  // After paying, Stripe tells us within seconds; keep looking until it does.
  const [waiting, setWaiting] = useState(false);
  const { data: session, error: sessionError } = useSession(waiting ? 3000 : false);
  const paid = !!session?.subscription_status && PAID_STATUSES.includes(session.subscription_status);
  useEffect(() => setWaiting(checkout === "success" && !paid), [checkout, paid]);

  const orgId = session?.org_id ?? "";
  const { data: keysData, isLoading: keysLoading } = useAPIKeys(orgId);
  const { data: subscription } = useSubscription(orgId);
  const { data: usage } = useUsage(orgId);
  const { data: pricing } = usePricing();
  const createKey = useCreateAPIKey();
  const revokeKey = useRevokeAPIKey();

  const [newKeyName, setNewKeyName] = useState("");
  const [newKeyScope, setNewKeyScope] = useState<KeyScope>("check");
  const [newKeyIdentity, setNewKeyIdentity] = useState("");
  const [createdKey, setCreatedKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [opening, setOpening] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const goToStripe = async (path: string, field: "checkoutUrl" | "portalUrl") => {
    setOpening(true);
    setError(null);
    try {
      await openStripe(path, field);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again.");
      setOpening(false);
    }
  };

  const handleCreateKey = () =>
    createKey.mutate(
      { orgId, name: newKeyName || "Default", scope: newKeyScope,
        identityDid: newKeyScope === "check" ? newKeyIdentity.trim() : undefined },
      {
        onSuccess: (data) => {
          setCreatedKey(data.api_key);
          setCopied(false);
          setNewKeyName("");
        },
      }
    );

  if (sessionError) {
    return (
      <p role="alert" className="text-sm text-destructive">
        Billing is not available right now. Email {CONTACT_EMAIL} if this continues.
      </p>
    );
  }

  const details = subscription?.subscription;
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold">Billing & API Keys</h1>
        <p className="text-muted-foreground mt-1">Your plan, payments, API keys and usage</p>
      </div>

      {checkout === "success" && (
        <p role="status" className="rounded-md border border-border bg-muted p-4 text-sm">
          {paid
            ? "Thank you. Your Pro plan is on."
            : "Thank you. We are waiting for Stripe to confirm; this usually takes a few seconds."}
        </p>
      )}
      {checkout === "cancelled" && (
        <p role="status" className="rounded-md border border-border bg-muted p-4 text-sm">
          Checkout was cancelled. Nothing was charged.
        </p>
      )}
      {error && (
        <p role="alert" className="rounded-md border border-destructive p-4 text-sm text-destructive">
          {error}
        </p>
      )}

      {session && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-3">
              Current plan <Badge>{session.tier.toUpperCase()}</Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted-foreground">
            {session.subscription_status === "past_due" && (
              <p className="text-destructive">
                Your last payment failed. Update your card under Manage billing to keep your plan.
              </p>
            )}
            {details?.current_period_end && paid && (
              <p>
                {details.cancel_at_period_end ? "Ends on " : "Renews on "}
                {formatDay(details.current_period_end)}
              </p>
            )}
            {!paid && session.trial_ends_at && (
              <p>
                {new Date(session.trial_ends_at) > new Date() ? "Trial ends on " : "Trial ended on "}
                {formatDay(session.trial_ends_at)}
              </p>
            )}
            {session.stripe_customer_id && (
              <Button
                variant="outline"
                disabled={opening}
                onClick={() => goToStripe("/api/billing/portal", "portalUrl")}
              >
                Manage billing or cancel
              </Button>
            )}
          </CardContent>
        </Card>
      )}

      {usage && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Total requests"
            value={usage.totals.total_requests.toLocaleString()}
            description={`${usage.limits.requests_per_day.toLocaleString()} a day allowed`}
            icon={<BarChart3 className="w-4 h-4" />}
          />
          <StatCard
            title="DIDs created"
            value={usage.totals.total_dids_created}
            description={`${usage.limits.max_dids} allowed`}
            icon={<Zap className="w-4 h-4" />}
          />
          <StatCard
            title="Skills registered"
            value={usage.totals.total_skills_registered}
            description={`${usage.limits.max_skills} allowed`}
            icon={<Building2 className="w-4 h-4" />}
          />
          <StatCard
            title="Rate limit"
            value={usage.limits.requests_per_minute}
            description="requests a minute"
            icon={<Clock className="w-4 h-4" />}
          />
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <Key className="w-5 h-5" /> API keys
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {createdKey && (
            <div className="rounded-md border border-border bg-muted p-4 space-y-2">
              <p className="text-sm font-medium">Copy this key now. It will not be shown again.</p>
              <code className="block break-all text-sm">{createdKey}</code>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={async () => {
                    await navigator.clipboard.writeText(createdKey);
                    setCopied(true);
                  }}
                >
                  {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                  {copied ? "Copied" : "Copy"}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setCreatedKey(null)}>
                  I saved it
                </Button>
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3 lg:flex-nowrap">
            <Input
              maxLength={64}
              aria-label="Key name"
              placeholder="Key name (for example Production)"
              value={newKeyName}
              onChange={(e) => setNewKeyName(e.target.value)}
            />
            <Select
              aria-label="What the key can do"
              value={newKeyScope}
              onChange={(e) => setNewKeyScope(e.target.value as KeyScope)}
            >
              <option value="check">For an agent: check actions and report events only</option>
              <option value="record">For a security system: read the decision record only</option>
              <option value="full">Full access: change rules, keys and quarantines</option>
            </Select>
            {newKeyScope === "check" && (
              <Input
                aria-label="The agent's identity"
                placeholder="Agent identity (did:trusthub:...)"
                maxLength={256}
                value={newKeyIdentity}
                onChange={(e) => setNewKeyIdentity(e.target.value)}
              />
            )}
            <Button onClick={handleCreateKey} disabled={!orgId || createKey.isPending || (newKeyScope === "check" && !newKeyIdentity.trim())}>
              <Plus className="w-4 h-4" /> Create key
            </Button>
          </div>
          <p className="text-sm text-muted-foreground">
            Give each agent its own key. It can only speak for that agent, and cannot change rules.
            Never give an agent a full key.
          </p>
          {createKey.error && (
            <p role="alert" className="text-sm text-destructive">{createKey.error.message}</p>
          )}

          {keysLoading && <p className="text-sm text-muted-foreground">Loading keys...</p>}
          {keysData?.keys.map((key) => (
            <div
              key={key.key_id}
              className="flex items-center justify-between rounded-md border border-border p-3"
            >
              <div>
                <span className="text-sm font-medium">{key.name}</span>
                <Badge variant="outline" className="ml-2">
                  {{ check: "Agent", record: "Record only", full: "Full access" }[key.scope]}
                </Badge>
                {key.revoked && <Badge variant="destructive" className="ml-2">Revoked</Badge>}
                <code className="block text-xs text-muted-foreground">{key.key_prefix}</code>
                {key.identity_did && (
                  <span className="block break-all text-xs text-muted-foreground">{key.identity_did}</span>
                )}
              </div>
              <div className="flex items-center gap-3 text-xs text-muted-foreground">
                {key.last_used_at && <span>Last used {formatDay(key.last_used_at)}</span>}
                {!key.revoked &&
                  (key.scope !== "full" ||
                    keysData.keys.filter((k) => !k.revoked && k.scope === "full").length > 1) && (
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label={`Revoke ${key.name}`}
                    onClick={() => revokeKey.mutate(key.key_id)}
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                )}
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      {pricing && session && (
        <div id="pricing">
          <h2 className="text-lg font-semibold mb-4">Plans</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {Object.entries(pricing.tiers).map(([name, tier]) => (
              <Card key={name}>
                <CardHeader>
                  <CardTitle className="text-lg">{tier.name}</CardTitle>
                  <p className="text-2xl font-bold">{tier.price}</p>
                  <p className="text-sm text-muted-foreground">{tier.description}</p>
                </CardHeader>
                <CardContent className="space-y-4">
                  <ul className="space-y-1 text-sm">
                    <li>{tier.limits.requests_per_day.toLocaleString()} requests a day</li>
                    <li>{tier.limits.max_dids.toLocaleString()} DIDs</li>
                    <li>{tier.limits.max_skills.toLocaleString()} skills</li>
                    {tier.limits.federation_enabled && <li>Federation</li>}
                    {tier.limits.adr_enabled && <li>ADR (threat detection)</li>}
                    {tier.limits.aarts_enabled && <li>AARTS (runtime safety)</li>}
                    {tier.limits.beacon_enabled && <li>Beacon (threat intelligence)</li>}
                    {tier.limits.audit_export_enabled && <li>Audit export</li>}
                    {tier.limits.priority_support && <li>Priority support</li>}
                  </ul>
                  {name === "pro" && !paid && (
                    <Button
                      className="w-full"
                      disabled={opening}
                      onClick={() => goToStripe("/api/billing/checkout", "checkoutUrl")}
                    >
                      {opening
                        ? "Opening Stripe..."
                        : session.trial_available
                          ? `Start ${pricing.free_trial_days}-day free trial`
                          : "Upgrade to Pro"}
                    </Button>
                  )}
                  {name === "enterprise" && (
                    <a className="block text-center text-sm font-medium underline" href={SALES_URL}>
                      Contact sales
                    </a>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
