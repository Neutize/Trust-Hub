"use client";

import { useState } from "react";
import { useBeacons, usePublishBeacon } from "@/lib/hooks/use-beacon";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate } from "@/lib/utils/format";

const severityVariant = (severity: string) => {
  switch (severity) {
    case "critical": return "destructive" as const;
    case "high": return "destructive" as const;
    case "medium": return "warning" as const;
    case "low": return "secondary" as const;
    default: return "outline" as const;
  }
};

const isExpired = (expiresAt?: string | null) => {
  if (!expiresAt) return false;
  return new Date(expiresAt) < new Date();
};

export default function BeaconPage() {
  const [showPublish, setShowPublish] = useState(false);
  const [severity, setSeverity] = useState("medium");
  const [alertType, setAlertType] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [indicators, setIndicators] = useState("");
  const [affectedDids, setAffectedDids] = useState("");

  const beacons = useBeacons({ limit: 50 });
  const publish = usePublishBeacon();

  const handlePublish = async () => {
    if (!alertType || !title || !description) return;
    await publish.mutateAsync({
      severity,
      alert_type: alertType,
      title,
      description,
      indicators: indicators.split(",").map((i) => i.trim()).filter(Boolean),
      affected_dids: affectedDids.split(",").map((s) => s.trim()).filter(Boolean),
    });
    setAlertType("");
    setTitle("");
    setDescription("");
    setIndicators("");
    setAffectedDids("");
    setShowPublish(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Threat Beacons</h1>
          <p className="text-muted-foreground mt-1">Publish and monitor threat intelligence beacons</p>
        </div>
        <Button onClick={() => setShowPublish(!showPublish)}>
          {showPublish ? "Cancel" : "Publish Beacon"}
        </Button>
      </div>

      {showPublish && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Publish Threat Beacon</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} />
              <Input placeholder="Alert type (e.g. active_threat)" value={alertType} onChange={(e) => setAlertType(e.target.value)} />
              <Select value={severity} onChange={(e) => setSeverity(e.target.value)}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </Select>
              <Input placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
              <Input placeholder="Indicators (comma-separated)" value={indicators} onChange={(e) => setIndicators(e.target.value)} />
              <Input placeholder="Affected DIDs (comma-separated)" value={affectedDids} onChange={(e) => setAffectedDids(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handlePublish} disabled={publish.isPending}>
              {publish.isPending ? "Publishing..." : "Publish"}
            </Button>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Threat Beacons ({beacons.data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {beacons.isLoading ? (
            <TableSkeleton cols={6} />
          ) : beacons.error ? (
            <p className="text-destructive text-sm">Failed to load beacons: {beacons.error.message}</p>
          ) : !beacons.data?.beacons?.length ? (
            <EmptyState
              title="No beacons"
              description="No threat beacons have been published yet."
              action={{ label: "Publish Beacon", onClick: () => setShowPublish(true) }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Severity</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Type</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Title</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Source</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Expires</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Published</th>
                  </tr>
                </thead>
                <tbody>
                  {beacons.data.beacons.map((beacon) => (
                    <tr key={beacon.beacon_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2">
                        <Badge variant={severityVariant(beacon.severity)}>{beacon.severity}</Badge>
                      </td>
                      <td className="py-3 px-2"><Badge variant="outline">{beacon.alert_type}</Badge></td>
                      <td className="py-3 px-2 font-medium">{beacon.title}</td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{beacon.source_org}</td>
                      <td className="py-3 px-2">
                        {isExpired(beacon.expires_at) ? (
                          <Badge variant="outline">Expired</Badge>
                        ) : (
                          <Badge variant="success">Active</Badge>
                        )}
                      </td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(beacon.published_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
