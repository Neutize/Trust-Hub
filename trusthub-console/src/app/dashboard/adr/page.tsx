"use client";

import { useState } from "react";
import { useAlerts, useProfiles, useQuarantineAgent, useResolveIncident } from "@/lib/hooks/use-adr";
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

const riskVariant = (level: string) => {
  switch (level) {
    case "critical": return "destructive" as const;
    case "high": return "destructive" as const;
    case "medium": return "warning" as const;
    case "low": return "success" as const;
    default: return "outline" as const;
  }
};

const profileStatusVariant = (status: string) => {
  switch (status) {
    case "normal": return "success" as const;
    case "monitoring": return "warning" as const;
    case "quarantined": return "destructive" as const;
    default: return "outline" as const;
  }
};

export default function ADRPage() {
  const [severityFilter, setSeverityFilter] = useState("");
  const [quarantineDid, setQuarantineDid] = useState("");
  const [quarantineReason, setQuarantineReason] = useState("");

  const alerts = useAlerts({ severity: severityFilter || undefined, limit: 50 });
  const profiles = useProfiles({ limit: 50 });
  const quarantine = useQuarantineAgent();
  const resolve = useResolveIncident();

  const handleQuarantine = async () => {
    if (!quarantineDid || !quarantineReason) return;
    await quarantine.mutateAsync({ agentDid: quarantineDid, reason: quarantineReason });
    setQuarantineDid("");
    setQuarantineReason("");
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Anomaly Detection & Response</h1>
        <p className="text-muted-foreground mt-1">Monitor agent behavior and respond to threats</p>
      </div>

      <div className="flex gap-4">
        <Select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="max-w-xs">
          <option value="">All severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </Select>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Active Alerts ({alerts.data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {alerts.isLoading ? (
            <TableSkeleton cols={5} />
          ) : alerts.error ? (
            <p className="text-destructive text-sm">Failed to load alerts: {alerts.error.message}</p>
          ) : !alerts.data?.alerts?.length ? (
            <EmptyState title="No alerts" description="No threat alerts detected." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Severity</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Type</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Agent</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Description</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Time</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {alerts.data.alerts.map((alert) => (
                    <tr key={alert.alert_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2">
                        <Badge variant={severityVariant(alert.severity)}>{alert.severity}</Badge>
                      </td>
                      <td className="py-3 px-2"><Badge variant="outline">{alert.alert_type}</Badge></td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(alert.agent_did, 24)}</td>
                      <td className="py-3 px-2 text-xs max-w-xs truncate">{alert.description}</td>
                      <td className="py-3 px-2"><Badge variant="secondary">{alert.status}</Badge></td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(alert.triggered_at)}</td>
                      <td className="py-3 px-2">
                        {alert.status === "open" && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => resolve.mutate(alert.alert_id)}
                            disabled={resolve.isPending}
                          >
                            Resolve
                          </Button>
                        )}
                      </td>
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
          <CardTitle className="text-lg">Agent Profiles ({profiles.data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {profiles.isLoading ? (
            <TableSkeleton cols={5} />
          ) : profiles.error ? (
            <p className="text-destructive text-sm">Failed to load profiles: {profiles.error.message}</p>
          ) : !profiles.data?.profiles?.length ? (
            <EmptyState title="No profiles" description="No agent behavior profiles recorded yet." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Agent</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Anomaly Score</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Risk Level</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Events</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Last Activity</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {profiles.data.profiles.map((profile) => (
                    <tr key={profile.profile_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(profile.agent_did, 24)}</td>
                      <td className="py-3 px-2 font-bold">{(profile.anomaly_score * 100).toFixed(1)}%</td>
                      <td className="py-3 px-2">
                        <Badge variant={riskVariant(profile.risk_level)}>{profile.risk_level}</Badge>
                      </td>
                      <td className="py-3 px-2">
                        <Badge variant={profileStatusVariant(profile.status)}>{profile.status}</Badge>
                      </td>
                      <td className="py-3 px-2">{profile.total_events}</td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(profile.last_activity)}</td>
                      <td className="py-3 px-2">
                        {profile.status !== "quarantined" && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              setQuarantineDid(profile.agent_did);
                              setQuarantineReason("Manual quarantine from ADR console");
                              quarantine.mutate({ agentDid: profile.agent_did, reason: "Manual quarantine from ADR console" });
                            }}
                            disabled={quarantine.isPending}
                          >
                            Quarantine
                          </Button>
                        )}
                      </td>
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
