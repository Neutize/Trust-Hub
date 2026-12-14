"use client";

import { useState } from "react";
import Link from "next/link";
import { usePolicies, useCreatePolicy, useDeletePolicy, useCheckRequest } from "@/lib/hooks/use-aarts";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { splitList } from "@/lib/policy-rules";

export default function AARTSPage() {
  const [showPolicyForm, setShowPolicyForm] = useState(false);
  const [showCheckForm, setShowCheckForm] = useState(false);
  const [policyName, setPolicyName] = useState("");
  const [policyDesc, setPolicyDesc] = useState("");
  const [maxAnomalyScore, setMaxAnomalyScore] = useState("0.7");
  const [allowedResources, setAllowedResources] = useState("");
  const [blockedResources, setBlockedResources] = useState("");
  const [requireVerifiedSkills, setRequireVerifiedSkills] = useState(false);
  const [checkIdentityDid, setCheckIdentityDid] = useState("");
  const [checkEntityType, setCheckEntityType] = useState("agent");
  const [checkAction, setCheckAction] = useState("");
  const [checkResource, setCheckResource] = useState("");

  const policies = usePolicies();
  const createPolicy = useCreatePolicy();
  const deletePolicy = useDeletePolicy();
  const check = useCheckRequest();

  const handleCreatePolicy = async () => {
    if (!policyName) return;
    const allowed = splitList(allowedResources);
    try {
      await createPolicy.mutateAsync({
        name: policyName,
        description: policyDesc,
        max_anomaly_score: maxAnomalyScore === "" ? 0.7 : Number(maxAnomalyScore),
        allowed_resources: allowed.length ? allowed : ["*"],
        blocked_resources: splitList(blockedResources),
        require_verified_skills: requireVerifiedSkills,
      });
    } catch {
      return; // the message is shown below the form
    }
    setAllowedResources("");
    setBlockedResources("");
    setPolicyName("");
    setPolicyDesc("");
    setMaxAnomalyScore("0.7");
    setRequireVerifiedSkills(false);
    setShowPolicyForm(false);
  };

  const handleCheck = async () => {
    if (!checkIdentityDid || !checkAction || !checkResource) return;
    await check.mutateAsync({
      identity_did: checkIdentityDid,
      entity_type: checkEntityType,
      action: checkAction,
      resource: checkResource,
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">AARTS Security</h1>
          <p className="text-muted-foreground mt-1">AI Agent Runtime Safety Standard policy engine</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => { setShowCheckForm(!showCheckForm); setShowPolicyForm(false); }}>
            {showCheckForm ? "Cancel" : "Test Request"}
          </Button>
          <Button onClick={() => { setShowPolicyForm(!showPolicyForm); setShowCheckForm(false); }}>
            {showPolicyForm ? "Cancel" : "Create Policy"}
          </Button>
        </div>
      </div>

      {showPolicyForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Create Security Policy</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Policy name" value={policyName} onChange={(e) => setPolicyName(e.target.value)} />
              <Input placeholder="Description" value={policyDesc} onChange={(e) => setPolicyDesc(e.target.value)} />
              <Input
                type="number"
                step="0.1"
                min="0"
                max="1"
                placeholder="Max anomaly score (0-1)"
                value={maxAnomalyScore}
                onChange={(e) => setMaxAnomalyScore(e.target.value)}
              />
              <Input placeholder="Only these resources (empty means all): crm:*, files/public/*" value={allowedResources} onChange={(e) => setAllowedResources(e.target.value)} />
              <Input placeholder="Never these resources: db:production*, payroll:*" value={blockedResources} onChange={(e) => setBlockedResources(e.target.value)} />
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={requireVerifiedSkills}
                  onChange={(e) => setRequireVerifiedSkills(e.target.checked)}
                />
                Require verified skills
              </label>
            </div>
            <p className="text-sm text-muted-foreground mt-3">
              These limits cover every action. To allow reading but not writing, add rules on the{" "}
              <Link className="underline" href="/dashboard/policy">Policy page</Link>.
            </p>
            {createPolicy.error && <p role="alert" className="text-destructive text-sm mt-2">{createPolicy.error.message}</p>}
            <Button className="mt-4" onClick={handleCreatePolicy} disabled={createPolicy.isPending}>
              {createPolicy.isPending ? "Creating..." : "Create Policy"}
            </Button>
          </CardContent>
        </Card>
      )}

      {showCheckForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Check Request</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <Input placeholder="Identity DID" value={checkIdentityDid} onChange={(e) => setCheckIdentityDid(e.target.value)} />
              <Select value={checkEntityType} onChange={(e) => setCheckEntityType(e.target.value)}>
                <option value="agent">Agent</option>
                <option value="human">Human</option>
                <option value="orchestrator">Orchestrator</option>
              </Select>
              <Input placeholder="Action" value={checkAction} onChange={(e) => setCheckAction(e.target.value)} />
              <Input placeholder="Resource" value={checkResource} onChange={(e) => setCheckResource(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handleCheck} disabled={check.isPending}>
              {check.isPending ? "Checking..." : "Check"}
            </Button>
            {check.data && (
              <div className="mt-4 p-4 rounded-md bg-muted/50">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium">Decision:</span>
                  <Badge variant={check.data.decision === "allow" ? "success" : check.data.decision === "deny" ? "destructive" : "warning"}>
                    {check.data.decision.toUpperCase()}
                  </Badge>
                </div>
                {check.data.reason && (
                  <p className="text-sm text-muted-foreground mt-2">{check.data.reason}</p>
                )}
                {check.data.alerts.length > 0 && (
                  <p className="text-sm text-muted-foreground mt-1">Alerts: {check.data.alerts.join(", ")}</p>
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
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Entity Types</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Max Anomaly</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Resources</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Enabled</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {policies.data.policies.map((policy) => (
                    <tr key={policy.policy_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2">
                        <div className="font-medium">{policy.name}</div>
                        {policy.description && (
                          <div className="text-xs text-muted-foreground">{policy.description}</div>
                        )}
                      </td>
                      <td className="py-3 px-2">
                        <div className="flex gap-1 flex-wrap">
                          {policy.entity_types.map((t) => (
                            <Badge key={t} variant="secondary">{t}</Badge>
                          ))}
                        </div>
                      </td>
                      <td className="py-3 px-2">{policy.max_anomaly_score}</td>
                      <td className="py-3 px-2 text-xs">
                        <div>Only: {policy.allowed_resources.includes("*") ? "all" : policy.allowed_resources.join(", ")}</div>
                        {policy.blocked_resources.length > 0 && <div>Never: {policy.blocked_resources.join(", ")}</div>}
                      </td>
                      <td className="py-3 px-2">
                        <Badge variant={policy.enabled ? "success" : "secondary"}>
                          {policy.enabled ? "Enabled" : "Disabled"}
                        </Badge>
                      </td>
                      <td className="py-3 px-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => deletePolicy.mutate(policy.policy_id)}
                          disabled={deletePolicy.isPending}
                        >
                          Delete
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
    </div>
  );
}
