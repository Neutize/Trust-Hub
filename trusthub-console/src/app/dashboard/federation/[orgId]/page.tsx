"use client";

import { use, useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useFederationConfig, useSetFederationConfig, useOrgStats } from "@/lib/hooks/use-org";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from "@/components/ui/card";
import { StatCard } from "@/components/shared/stat-card";
import { CardSkeleton } from "@/components/shared/loading-skeleton";

export default function FederationConfigPage({ params }: { params: Promise<{ orgId: string }> }) {
  const { orgId } = use(params);
  const router = useRouter();
  const { data: config, isLoading } = useFederationConfig(orgId);
  const { data: stats } = useOrgStats(orgId);
  const setConfig = useSetFederationConfig();
  const [trustedOrgs, setTrustedOrgs] = useState("");
  const [trustMode, setTrustMode] = useState("direct");

  useEffect(() => {
    if (config) {
      setTrustedOrgs(config.trusted_orgs?.join(", ") || "");
      setTrustMode(config.trust_mode || "direct");
    }
  }, [config]);

  const handleSave = async () => {
    await setConfig.mutateAsync({
      orgId,
      config: {
        trusted_orgs: trustedOrgs.split(",").map((o) => o.trim()).filter(Boolean),
        trust_mode: trustMode,
      },
    });
  };

  if (isLoading) return <CardSkeleton />;

  return (
    <div className="space-y-6">
      <Button variant="ghost" size="sm" onClick={() => router.back()}>&larr; Back</Button>
      <h1 className="text-2xl font-bold">Federation: {orgId}</h1>

      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <StatCard title="Total DIDs" value={stats.total_dids} />
          <StatCard title="Credentials" value={stats.credential_count} />
          <StatCard title="Delegations" value={stats.delegation_count} />
        </div>
      )}

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-lg">Federation Config</CardTitle>
            <Badge variant={config?.status === "active" ? "success" : "secondary"}>
              {config?.status ?? "not_configured"}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <label className="text-sm font-medium">Trusted Organizations (comma-separated)</label>
            <Input value={trustedOrgs} onChange={(e) => setTrustedOrgs(e.target.value)} placeholder="e.g., globex, initech" />
          </div>
          <div>
            <label className="text-sm font-medium">Trust Mode</label>
            <Select value={trustMode} onChange={(e) => setTrustMode(e.target.value)}>
              <option value="direct">Direct</option>
              <option value="transitive">Transitive</option>
              <option value="delegated">Delegated</option>
            </Select>
          </div>
        </CardContent>
        <CardFooter>
          <Button onClick={handleSave} disabled={setConfig.isPending}>
            {setConfig.isPending ? "Saving..." : "Save Configuration"}
          </Button>
        </CardFooter>
      </Card>
    </div>
  );
}
