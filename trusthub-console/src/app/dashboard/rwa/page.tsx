"use client";

import Link from "next/link";
import { useJurisdictions, useRWACredentials, useRWATokens, useGovernanceRecords, useRWASubscription } from "@/lib/hooks/use-rwa";
import { StatCard } from "@/components/shared/stat-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { PageSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDate } from "@/lib/utils/format";

export default function RWAOverviewPage() {
  const jurisdictions = useJurisdictions({ limit: 50 });
  const credentials = useRWACredentials({ limit: 50 });
  const tokens = useRWATokens({ limit: 50 });
  const governance = useGovernanceRecords({ limit: 10 });
  const subscription = useRWASubscription();

  const isLoading = jurisdictions.isLoading || credentials.isLoading || tokens.isLoading;

  if (isLoading) return <PageSkeleton />;

  const totalJurisdictions = jurisdictions.data?.total ?? 0;
  const totalCredentials = credentials.data?.total ?? 0;
  const totalTokens = tokens.data?.total ?? 0;
  const totalRecords = governance.data?.total ?? 0;

  return (
    <div className="space-y-6">
      {subscription.data && (
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Badge variant={subscription.data.tier === "trial" ? "warning" : "success"}>
                  {subscription.data.tier.toUpperCase()}
                </Badge>
                <span className="text-sm text-muted-foreground">
                  {subscription.data.tier === "trial" && subscription.data.trial_days_remaining !== undefined
                    ? `${subscription.data.trial_days_remaining} trial days remaining`
                    : `${subscription.data.status} subscription`}
                </span>
              </div>
              <span className="text-xs text-muted-foreground">
                {subscription.data.jurisdictions_limit} jurisdictions / {subscription.data.tokens_limit} tokens
              </span>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">RWA Governance</h1>
          <p className="text-muted-foreground mt-1">Real-world asset tokenization with cross-border compliance</p>
        </div>
        <Link href="/dashboard/rwa/jurisdictions">
          <Button>Register Jurisdiction</Button>
        </Link>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Jurisdictions" value={totalJurisdictions} description="Registered jurisdictions" />
        <StatCard title="Credentials" value={totalCredentials} description="Active property credentials" />
        <StatCard title="Tokens" value={totalTokens} description="Tokenized assets" />
        <StatCard title="Governance Records" value={totalRecords} description="Chain-linked records" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg">Recent Governance Records</CardTitle>
              <Link href="/dashboard/rwa/jurisdictions" className="text-sm text-muted-foreground hover:text-foreground">
                View all
              </Link>
            </div>
          </CardHeader>
          <CardContent>
            {!governance.data?.records?.length ? (
              <EmptyState title="No records" description="No governance records yet." />
            ) : (
              <div className="space-y-3">
                {governance.data.records.map((record) => (
                  <div key={record.record_id} className="flex items-center justify-between text-sm">
                    <div>
                      <Badge variant="outline" className="mr-2">{record.action}</Badge>
                      <span className="text-muted-foreground">{record.jurisdiction_id}</span>
                    </div>
                    <span className="text-xs text-muted-foreground">{formatDate(record.created_at)}</span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg">Quick Links</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <Link href="/dashboard/rwa/jurisdictions" className="block p-3 rounded-md hover:bg-muted/50 text-sm">
                Jurisdictions &mdash; Register and manage jurisdictions
              </Link>
              <Link href="/dashboard/rwa/credentials" className="block p-3 rounded-md hover:bg-muted/50 text-sm">
                Credentials &mdash; Issue property credentials
              </Link>
              <Link href="/dashboard/rwa/tokens" className="block p-3 rounded-md hover:bg-muted/50 text-sm">
                Tokens &mdash; Tokenize real-world assets
              </Link>
              <Link href="/dashboard/rwa/transfers" className="block p-3 rounded-md hover:bg-muted/50 text-sm">
                Transfers &mdash; Cross-border transfers with compliance
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
