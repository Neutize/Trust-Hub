"use client";

import { useState } from "react";
import {
  useAlerts,
  useQuarantined,
  useIncidents,
  useQuarantineIdentity,
  useUnquarantineIdentity,
  useResolveIncident,
  useAdrStats,
  useMonitoredIdentities,
  useSlowMisuse,
  useSetSlowMisuse,
} from "@/lib/hooks/use-adr";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate, formatScore } from "@/lib/utils/format";

const severityVariant = (severity: string) => {
  switch (severity) {
    case "critical": return "destructive" as const;
    case "high": return "destructive" as const;
    case "medium": return "warning" as const;
    case "low": return "secondary" as const;
    default: return "outline" as const;
  }
};

const label = (code: string) => code.replaceAll("_", " ");

export default function ADRPage() {
  const [identityFilter, setIdentityFilter] = useState("");
  const [quarantineDid, setQuarantineDid] = useState("");
  const [quarantineReason, setQuarantineReason] = useState("");

  const stats = useAdrStats();
  const identities = useMonitoredIdentities();
  const alerts = useAlerts({ identity_did: identityFilter || undefined, limit: 50 });
  const quarantined = useQuarantined();
  const incidents = useIncidents({ limit: 50 });
  const quarantine = useQuarantineIdentity();
  const unquarantineMutation = useUnquarantineIdentity();
  const resolve = useResolveIncident();
  const slow = useSlowMisuse();
  const setSlow = useSetSlowMisuse();

  const handleQuarantine = async () => {
    if (!quarantineDid || !quarantineReason) return;
    await quarantine.mutateAsync({ identityDid: quarantineDid, reason: quarantineReason });
    setQuarantineDid("");
    setQuarantineReason("");
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Agent Detection & Response</h1>
        <p className="text-muted-foreground mt-1">Runtime checks and reported events are scored here. Quarantine stops an agent's checks at once.</p>
      </div>

      {/* Stats */}
      {stats.data && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Card>
            <CardContent className="pt-4">
              <p className="text-sm text-muted-foreground">Alerts</p>
              <p className="text-2xl font-bold">{stats.data.total_alerts}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-sm text-muted-foreground">Unresolved Incidents</p>
              <p className="text-2xl font-bold">{stats.data.unresolved_incidents}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-sm text-muted-foreground">Quarantined</p>
              <p className="text-2xl font-bold">{stats.data.quarantined_identities}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-sm text-muted-foreground">Monitored Identities</p>
              <p className="text-2xl font-bold">{stats.data.monitored_identities}</p>
            </CardContent>
          </Card>
        </div>
      )}

      {slow.data && (
        <Card>
          <CardHeader><CardTitle className="text-lg">Slow, quiet misuse</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            <label className="text-sm block max-w-md">When an agent leaves its usual work
              <Select
                className="mt-1"
                value={slow.data.mode}
                disabled={setSlow.isPending}
                onChange={(e) => setSlow.mutate(e.target.value as "off" | "warn" | "stop")}
              >
                <option value="warn">Warn me, once a day for each agent</option>
                <option value="stop">Stop the agent until a person releases it</option>
                <option value="off">Do not look for this</option>
              </Select>
            </label>
            <p className="text-sm text-muted-foreground">
              It learns each agent&apos;s usual work for at least three days before it says anything: {slow.data.learned} of{" "}
              {slow.data.agents} agents learned. It is new and tested with simulated agents. Start with warnings.
            </p>
            {setSlow.error && <p role="alert" className="text-destructive text-sm">{setSlow.error.message}</p>}
          </CardContent>
        </Card>
      )}

      {/* Filter */}
      <div className="flex gap-4">
        <Input
          placeholder="Filter by identity DID..."
          value={identityFilter}
          onChange={(e) => setIdentityFilter(e.target.value)}
          className="max-w-md"
        />
      </div>

      {/* Monitored identities */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Monitored Identities ({identities.data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {identities.isLoading ? (
            <TableSkeleton cols={5} />
          ) : identities.error ? (
            <p className="text-destructive text-sm">Failed to load identities: {identities.error.message}</p>
          ) : !identities.data?.profiles?.length ? (
            <EmptyState
              title="No activity yet"
              description="Send agent actions to POST /console/aarts/check or /console/adr/events with your API key."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Identity</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Type</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Events, 30 days</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Unusual behavior</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Last activity</th>
                  </tr>
                </thead>
                <tbody>
                  {identities.data.profiles.map((p) => (
                    <tr key={p.identity_did} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(p.identity_did, 24)}</td>
                      <td className="py-3 px-2">{p.entity_type}</td>
                      <td className="py-3 px-2">{p.total_events}</td>
                      <td className="py-3 px-2">
                        {p.quarantined ? (
                          <Badge variant="destructive">quarantined</Badge>
                        ) : p.baseline_ready ? (
                          formatScore(p.anomaly_score)
                        ) : (
                          <span className="text-muted-foreground">Still learning</span>
                        )}
                      </td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(p.last_activity)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Alerts */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Alerts ({alerts.data?.total ?? 0})</CardTitle>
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
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Identity</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Description</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Time</th>
                  </tr>
                </thead>
                <tbody>
                  {alerts.data.alerts.map((alert) => (
                    <tr key={alert.alert_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2">
                        <Badge variant={severityVariant(alert.severity)}>{alert.severity}</Badge>
                      </td>
                      <td className="py-3 px-2"><Badge variant="outline">{label(alert.threat_type)}</Badge></td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(alert.identity_did, 24)}</td>
                      <td className="py-3 px-2 text-xs max-w-xs truncate">{alert.description}</td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(alert.timestamp)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Incidents */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Incidents ({incidents.data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {incidents.isLoading ? (
            <TableSkeleton cols={5} />
          ) : incidents.error ? (
            <p className="text-destructive text-sm">Failed to load incidents: {incidents.error.message}</p>
          ) : !incidents.data?.incidents?.length ? (
            <EmptyState title="No incidents" description="No incidents recorded yet." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Incident</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Identity</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Action</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Reason</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Created</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {incidents.data.incidents.map((incident) => (
                    <tr key={incident.incident_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{incident.incident_id.slice(0, 12)}</td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(incident.alert.identity_did, 24)}</td>
                      <td className="py-3 px-2"><Badge variant="outline">{label(incident.action_taken)}</Badge></td>
                      <td className="py-3 px-2"><Badge variant={incident.resolved ? "secondary" : "warning"}>{incident.resolved ? "resolved" : "open"}</Badge></td>
                      <td className="py-3 px-2 text-xs max-w-xs truncate">{incident.alert.description}</td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(incident.created_at)}</td>
                      <td className="py-3 px-2">
                        {!incident.resolved && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => resolve.mutate({ incidentId: incident.incident_id })}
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

      {/* Quarantined Identities */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Quarantined Identities ({quarantined.data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {quarantined.isLoading ? (
            <TableSkeleton cols={3} />
          ) : quarantined.error ? (
            <p className="text-destructive text-sm">Failed to load quarantine list: {quarantined.error.message}</p>
          ) : !quarantined.data?.quarantined?.length ? (
            <EmptyState title="No quarantined identities" description="No identities are currently quarantined." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Identity</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Reason</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Quarantined At</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {quarantined.data.quarantined.map((q) => (
                    <tr key={q.identity_did} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(q.identity_did, 24)}</td>
                      <td className="py-3 px-2 text-xs">{q.reason}</td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(q.quarantined_at)}</td>
                      <td className="py-3 px-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => unquarantineMutation.mutate({ identityDid: q.identity_did, wasAttack: false })}
                          disabled={unquarantineMutation.isPending}
                        >
                          Release: false alarm
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => unquarantineMutation.mutate({ identityDid: q.identity_did, wasAttack: true })}
                          disabled={unquarantineMutation.isPending}
                        >
                          Release: it was an attack
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Manual Quarantine Form */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Manual Quarantine</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex gap-4 items-end">
            <div className="flex-1">
              <label className="text-sm font-medium text-muted-foreground">Identity DID</label>
              <Input
                placeholder="did:trusthub:..."
                value={quarantineDid}
                onChange={(e) => setQuarantineDid(e.target.value)}
              />
            </div>
            <div className="flex-1">
              <label className="text-sm font-medium text-muted-foreground">Reason</label>
              <Input
                placeholder="Reason for quarantine"
                value={quarantineReason}
                onChange={(e) => setQuarantineReason(e.target.value)}
              />
            </div>
            <Button onClick={handleQuarantine} disabled={quarantine.isPending || !quarantineDid || !quarantineReason}>
              Quarantine
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
