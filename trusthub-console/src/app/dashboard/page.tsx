"use client";

import Link from "next/link";
import { useOrgs } from "@/lib/hooks/use-org";
import { useAuditStats } from "@/lib/hooks/use-audit";
import { useLedgerEntries } from "@/lib/hooks/use-ledger";
import { useIdentityStats } from "@/lib/hooks/use-identity";
import { StatCard } from "@/components/shared/stat-card";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PageSkeleton } from "@/components/shared/loading-skeleton";
import { formatDid, formatDate } from "@/lib/utils/format";

export default function OverviewPage() {
  const orgs = useOrgs();
  const auditStats = useAuditStats();
  const recentEntries = useLedgerEntries({ limit: 5 });
  const identityStats = useIdentityStats();

  const isLoading = orgs.isLoading || auditStats.isLoading;

  if (isLoading) return <PageSkeleton />;

  const totalDids = identityStats.data?.total ?? 0;
  const totalOrgs = orgs.data?.organizations?.length ?? 0;
  const totalAudit = auditStats.data?.total ?? 0;
  const totalLedger = recentEntries.data?.entries?.length ?? 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground mt-1">Trust Hub infrastructure overview</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total DIDs" value={totalDids} description="Decentralized identifiers" />
        <StatCard title="Organizations" value={totalOrgs} description="Registered orgs" />
        <StatCard title="Audit Entries" value={totalAudit} description="Hash-chained records" />
        <StatCard title="Ledger Entries" value={totalLedger} description="Trust records" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Organizations</CardTitle>
          </CardHeader>
          <CardContent>
            {orgs.data?.organizations?.length === 0 ? (
              <p className="text-sm text-muted-foreground">No organizations yet</p>
            ) : (
              <div className="space-y-3">
                {orgs.data?.organizations?.map((org) => (
                  <div key={org.org_id} className="flex items-center justify-between">
                    <span className="font-medium">{org.org_id}</span>
                    <Badge variant="secondary">{org.did_count} DIDs</Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg">Recent Ledger Activity</CardTitle>
              <Link href="/dashboard/ledger" className="text-sm text-muted-foreground hover:text-foreground">
                View all
              </Link>
            </div>
          </CardHeader>
          <CardContent>
            {recentEntries.data?.entries?.length === 0 ? (
              <p className="text-sm text-muted-foreground">No ledger entries yet</p>
            ) : (
              <div className="space-y-3">
                {recentEntries.data?.entries?.map((entry) => (
                  <div key={entry.entry_id} className="flex items-center justify-between text-sm">
                    <div>
                      <Badge variant="outline" className="mr-2">{entry.entry_type}</Badge>
                      <span className="text-muted-foreground">{formatDid(entry.subject_did)}</span>
                    </div>
                    <span className="text-xs text-muted-foreground">{formatDate(entry.timestamp)}</span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {auditStats.data && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Audit Summary</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <p className="text-sm text-muted-foreground">Total Entries</p>
                <p className="text-xl font-bold">{auditStats.data.total}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Unique Agents</p>
                <p className="text-xl font-bold">{auditStats.data.unique_agents}</p>
              </div>
              {Object.entries(auditStats.data.by_result || {}).map(([result, count]) => (
                <div key={result}>
                  <p className="text-sm text-muted-foreground capitalize">{result}</p>
                  <p className="text-xl font-bold">{count as number}</p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
