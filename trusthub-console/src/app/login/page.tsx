"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CONTACT_EMAIL, CONTACT_URL } from "@/lib/contact";

async function send(path: string, body: unknown) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Something went wrong. Try again.");
  return data;
}

/** Only ever go to a page inside the console, whatever the address bar says. */
function nextPage(): string {
  const next = new URLSearchParams(window.location.search).get("next") || "";
  return /^\/dashboard(\/[\w\-./%:]*)?$/.test(next) ? next : "/dashboard";
}

export default function LoginPage() {
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [apiKey, setApiKey] = useState("");
  const [orgId, setOrgId] = useState("");
  const [startTrial, setStartTrial] = useState(false);
  const [newKey, setNewKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (mode === "signin") {
        await send("/api/auth/login", { apiKey });
        window.location.assign(nextPage());
      } else {
        const created = await send("/api/auth/signup", { orgId, startTrial });
        setNewKey(created.api_key);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center bg-background p-6">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="text-xl">
            {newKey ? "Save your API key" : "Trust Hub Console"}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {newKey ? (
            <>
              <p className="text-sm text-muted-foreground">
                This key is how you sign in. We show it once and cannot recover it, so keep it in
                a password manager.
              </p>
              <code className="block break-all rounded-md border border-border bg-muted p-3 text-sm">
                {newKey}
              </code>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  onClick={async () => {
                    await navigator.clipboard.writeText(newKey);
                    setCopied(true);
                  }}
                >
                  {copied ? "Copied" : "Copy key"}
                </Button>
                <Button onClick={() => window.location.assign(nextPage())}>I saved it</Button>
              </div>
            </>
          ) : (
            <form onSubmit={submit} className="space-y-4">
              {mode === "signin" ? (
                <div className="space-y-1">
                  <label htmlFor="api-key" className="text-sm font-medium">API key</label>
                  <Input
                    id="api-key"
                    type="password"
                    autoComplete="current-password"
                    placeholder="th_live_..."
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    required
                  />
                </div>
              ) : (
                <>
                  <div className="space-y-1">
                    <label htmlFor="org" className="text-sm font-medium">Organization name</label>
                    <Input
                      id="org"
                      placeholder="acme-corp"
                      pattern="[a-z0-9][a-z0-9\-]{1,38}[a-z0-9]"
                      title="3 to 40 lowercase letters, numbers or hyphens"
                      value={orgId}
                      onChange={(e) => setOrgId(e.target.value)}
                      required
                    />
                    <p className="text-xs text-muted-foreground">
                      3 to 40 lowercase letters, numbers or hyphens.
                    </p>
                  </div>
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={startTrial}
                      onChange={(e) => setStartTrial(e.target.checked)}
                    />
                    Start the 14-day Pro trial now (no card needed)
                  </label>
                </>
              )}
              {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
              <Button type="submit" className="w-full" disabled={busy}>
                {busy ? "Please wait..." : mode === "signin" ? "Sign in" : "Create organization"}
              </Button>
              <Button
                type="button"
                variant="link"
                className="w-full"
                onClick={() => {
                  setMode(mode === "signin" ? "signup" : "signin");
                  setError(null);
                }}
              >
                {mode === "signin" ? "New here? Create an organization" : "I already have an API key"}
              </Button>
            </form>
          )}
          <p className="text-xs text-muted-foreground">
            Need help? <a className="underline" href={`${CONTACT_URL}?about=problem`}>{CONTACT_EMAIL}</a>
          </p>
        </CardContent>
      </Card>
    </main>
  );
}
