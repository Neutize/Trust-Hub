"use client";

import { useState } from "react";
import { usePolicies, useCreatePolicy, useEvaluateRequest, useSecurityStatus } from "@/lib/hooks/use-aarts";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { StatCard } from "@/components/shared/stat-card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDate } from "@/lib/utils/format";

const statusVariant = (status: string) => {
  switch (status) {
    case "running": return "success" as const;
    case "degraded": return "warning" as const;
    case "stopped": return "destructive" as const;
    default: return "outline" as const;
  }
};

export default function AARTSPage() {
  const [showPolicyForm, setShowPolicyForm] = useState(false);
  const [showEvalForm, setShowEvalForm] = useState(false);
  const [policyName, setPolicyName] = useState("");
  const [policyDesc, setPolicyDesc] = useState("");
  const [policyType, setPolicyType] = useState("access");
  const [evalAgentDid, setEvalAgentDid] = useState("");
  const [evalAction, setEvalAction] = useState("");
  const [evalResource, setEvalResource] = useState("");

  const policies = usePolicies({ limit: 50 });
  const createPolicy = useCreatePolicy();
  const evaluate = useEvaluateRequest();
  const securityStatus = useSecurityStatus();

  const handleCreatePolicy = async () => {
    if (!policyName || !policyDesc) return;
    await createPolicy.mutateAsync({
      name: policyName,
      description: policyDesc,
      policy_type: policyType,
      rules: {},
    });
    setPolicyName("");
    setPolicyDesc("");
    setPolicyType("access");
    setShowPolicyForm(false);
  };

  const handleEvaluate = async () => {
    if (!evalAgentDid || !evalAction || !evalResource) return;
    await evaluate.mutateAsync({
      request_id: crypto.randomUUID(),
      agent_did: evalAgentDid,
      action: evalAction,
      resource: evalResource,
      context: {},
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">AARTS Security</h1>
          <p className="text-muted-foreground mt-1">AI Agent Real-Time Security policy engine</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => { setShowEvalForm(!showEvalForm); setShowPolicyForm(false); }}>
            {showEvalForm ? "Cancel" : "Test Request"}
          </Button>
          <Button onClick={() => { setShowPolicyForm(!showPolicyForm); setShowEvalForm(false); }}>
            {showPolicyForm ? "Cancel" : "Create Policy"}
          </Button>
        </div>
      </div>

      {securityStatus.data && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center gap-2">
                <Badge variant={statusVariant(securityStatus.data.status)}>
                  {securityStatus.data.status.toUpperCase()}
                </Badge>
                <span className="text-sm text-muted-foreground">Engine Status</span>
              </div>
            </CardContent>
          </Card>
          <StatCard title="Policies Loaded" value={securityStatus.data.policies_loaded} />
          <StatCard title="Requests Processed" value={securityStatus.data.requests_processed} />
          <StatCard title="Requests Denied" value={securityStatus.data.requests_denied} />
          <StatCard title="Avg Latency" value={`${securityStatus.data.avg_latency_ms.toFixed(1)}ms`} />
        </div>
      )}

      {showPolicyForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Create Security Policy</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Input placeholder="Policy name" value={policyName} onChange={(e) => setPolicyName(e.target.value)} />
              <Input placeholder="Description" value={policyDesc} onChange={(e) => setPolicyDesc(e.target.value)} />
              <Select value={policyType} onChange={(e) => setPolicyType(e.target.value)}>
                <option value="access">Access</option>
                <option value="rate_limit">Rate Limit</option>
                <option value="content_filter">Content Filter</option>
                <option value="behavioral">Behavioral</option>
              </Select>
            </div>
            <Button className="mt-4" onClick={handleCreatePolicy} disabled={createPolicy.isPending}>
              {createPolicy.isPending ? "Creating..." : "Create Policy"}
            </Button>
          </CardContent>
        </Card>
      )}

      {showEvalForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Evaluate Request</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Input placeholder="Agent DID" value={evalAgentDid} onChange={(e) => setEvalAgentDid(e.target.value)} />
              <Input placeholder="Action" value={evalAction} onChange={(e) => setEvalAction(e.target.value)} />
              <Input placeholder="Resource" value={evalResource} onChange={(e) => setEvalResource(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handleEvaluate} disabled={evaluate.isPending}>
              {evaluate.isPending ? "Evaluating..." : "Evaluate"}
            </Button>
            {evaluate.data && (
              <div className="mt-4 p-4 rounded-md bg-muted/50">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium">Decision:</span>
                  <Badge variant={evaluate.data.decision === "allow" ? "success" : evaluate.data.decision === "deny" ? "destructive" : "warning"}>
                    {evaluate.data.decision.toUpperCase()}
                  </Badge>
                </div>
                {evaluate.data.reason && (
                  <p className="text-sm text-muted-foreground mt-2">{evaluate.data.reason}</p>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Security Policies ({policies.data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {policies.isLoading ? (
            <TableSkeleton cols={5} />
          ) : policies.error ? (
            <p className="text-destructive text-sm">Failed to load policies: {policies.error.message}</p>
          ) : !policies.data?.policies?.length ? (
            <EmptyState
              title="No policies"
              description="Create your first security policy to start protecting your agents."
              action={{ label: "Create Policy", onClick: () => setShowPolicyForm(true) }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Name</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Type</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Priority</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Enabled</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Created</th>
                  </tr>
                </thead>
                <tbody>
                  {policies.data.policies.map((policy) => (
                    <tr key={policy.policy_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-medium">{policy.name}</td>
                      <td className="py-3 px-2"><Badge variant="secondary">{policy.policy_type}</Badge></td>
                      <td className="py-3 px-2">{policy.priority}</td>
                      <td className="py-3 px-2">
                        <Badge variant={policy.enabled ? "success" : "secondary"}>
                          {policy.enabled ? "Enabled" : "Disabled"}
                        </Badge>
                      </td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(policy.created_at)}</td>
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
