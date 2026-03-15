"use client";

import { useState } from "react";
import { useBeacons, usePublishBeacon, useBeaconSubscriptions, useSubscribeBeacon } from "@/lib/hooks/use-beacon";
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

const beaconStatusVariant = (status: string) => {
  switch (status) {
    case "active": return "success" as const;
    case "resolved": return "secondary" as const;
    case "expired": return "outline" as const;
    default: return "outline" as const;
  }
};

export default function BeaconPage() {
  const [showPublish, setShowPublish] = useState(false);
  const [showSubscribe, setShowSubscribe] = useState(false);
  const [severity, setSeverity] = useState("medium");
  const [alertType, setAlertType] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [indicators, setIndicators] = useState("");
  const [affectedSystems, setAffectedSystems] = useState("");
  const [subAlertTypes, setSubAlertTypes] = useState("");
  const [subMinSeverity, setSubMinSeverity] = useState("medium");

  const beacons = useBeacons({ limit: 50 });
  const subscriptions = useBeaconSubscriptions({ limit: 50 });
  const publish = usePublishBeacon();
  const subscribe = useSubscribeBeacon();

  const handlePublish = async () => {
    if (!alertType || !title || !description) return;
    await publish.mutateAsync({
      severity,
      alert_type: alertType,
      title,
      description,
      indicators: indicators.split(",").map((i) => i.trim()).filter(Boolean),
      affected_systems: affectedSystems.split(",").map((s) => s.trim()).filter(Boolean),
    });
    setAlertType("");
    setTitle("");
    setDescription("");
    setIndicators("");
    setAffectedSystems("");
    setShowPublish(false);
  };

  const handleSubscribe = async () => {
    if (!subAlertTypes) return;
    await subscribe.mutateAsync({
      alert_types: subAlertTypes.split(",").map((t) => t.trim()).filter(Boolean),
      min_severity: subMinSeverity,
    });
    setSubAlertTypes("");
    setShowSubscribe(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Threat Beacons</h1>
          <p className="text-muted-foreground mt-1">Publish and subscribe to threat intelligence beacons</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => { setShowSubscribe(!showSubscribe); setShowPublish(false); }}>
            {showSubscribe ? "Cancel" : "Subscribe"}
          </Button>
          <Button onClick={() => { setShowPublish(!showPublish); setShowSubscribe(false); }}>
            {showPublish ? "Cancel" : "Publish Beacon"}
          </Button>
        </div>
      </div>

      {showPublish && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Publish Threat Beacon</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} />
              <Input placeholder="Alert type" value={alertType} onChange={(e) => setAlertType(e.target.value)} />
              <Select value={severity} onChange={(e) => setSeverity(e.target.value)}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </Select>
              <Input placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
              <Input placeholder="Indicators (comma-separated)" value={indicators} onChange={(e) => setIndicators(e.target.value)} />
              <Input placeholder="Affected systems (comma-separated)" value={affectedSystems} onChange={(e) => setAffectedSystems(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handlePublish} disabled={publish.isPending}>
              {publish.isPending ? "Publishing..." : "Publish"}
            </Button>
          </CardContent>
        </Card>
      )}

      {showSubscribe && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Subscribe to Beacons</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Alert types (comma-separated)" value={subAlertTypes} onChange={(e) => setSubAlertTypes(e.target.value)} />
              <Select value={subMinSeverity} onChange={(e) => setSubMinSeverity(e.target.value)}>
                <option value="low">Low (all alerts)</option>
                <option value="medium">Medium+</option>
                <option value="high">High+</option>
                <option value="critical">Critical only</option>
              </Select>
            </div>
            <Button className="mt-4" onClick={handleSubscribe} disabled={subscribe.isPending}>
              {subscribe.isPending ? "Subscribing..." : "Subscribe"}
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
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Publisher</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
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
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(beacon.publisher_did, 24)}</td>
                      <td className="py-3 px-2">
                        <Badge variant={beaconStatusVariant(beacon.status)}>{beacon.status}</Badge>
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

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Subscriptions ({subscriptions.data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {subscriptions.isLoading ? (
            <TableSkeleton cols={4} />
          ) : !subscriptions.data?.subscriptions?.length ? (
            <EmptyState
              title="No subscriptions"
              description="Subscribe to threat beacons to receive alerts."
              action={{ label: "Subscribe", onClick: () => setShowSubscribe(true) }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Subscriber</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Alert Types</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Min Severity</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Active</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Created</th>
                  </tr>
                </thead>
                <tbody>
                  {subscriptions.data.subscriptions.map((sub) => (
                    <tr key={sub.subscription_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(sub.subscriber_did, 24)}</td>
                      <td className="py-3 px-2">
                        <div className="flex gap-1 flex-wrap">
                          {sub.alert_types.map((t) => (
                            <Badge key={t} variant="outline">{t}</Badge>
                          ))}
                        </div>
                      </td>
                      <td className="py-3 px-2">
                        <Badge variant={severityVariant(sub.min_severity)}>{sub.min_severity}</Badge>
                      </td>
                      <td className="py-3 px-2">
                        <Badge variant={sub.active ? "success" : "secondary"}>
                          {sub.active ? "Active" : "Inactive"}
                        </Badge>
                      </td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(sub.created_at)}</td>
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
