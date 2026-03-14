"use client";

import { useAuditStats } from "@/lib/hooks/use-audit";
import { StatCard } from "@/components/shared/stat-card";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PageSkeleton } from "@/components/shared/loading-skeleton";

export default function AuditStatsPage() {
  const { data, isLoading } = useAuditStats();

  if (isLoading) return <PageSkeleton />;
  if (!data) return <p className="text-muted-foreground">No stats available</p>;

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Audit Statistics</h1>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatCard title="Total Entries" value={data.total} />
        <StatCard title="Unique Agents" value={data.unique_agents} />
        <StatCard title="Actions" value={Object.keys(data.by_action || {}).length} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader><CardTitle className="text-lg">By Action</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {Object.entries(data.by_action || {}).map(([action, count]) => (
              <div key={action} className="flex items-center justify-between">
                <span className="text-sm">{action}</span>
                <Badge variant="secondary">{count as number}</Badge>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle className="text-lg">By Result</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {Object.entries(data.by_result || {}).map(([result, count]) => (
              <div key={result} className="flex items-center justify-between">
                <span className="text-sm capitalize">{result}</span>
                <Badge variant={result === "success" ? "success" : result === "failure" ? "destructive" : "secondary"}>
                  {count as number}
                </Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
