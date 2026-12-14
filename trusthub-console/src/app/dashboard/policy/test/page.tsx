"use client";

import { useState } from "react";
import { useTestPolicy } from "@/lib/hooks/use-policy";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";

export default function PolicyTestPage() {
  const testPolicy = useTestPolicy();
  const [agentDid, setAgentDid] = useState("");
  const [action, setAction] = useState("*");
  const [resource, setResource] = useState("*");

  const handleTest = (e: React.FormEvent) => {
    e.preventDefault();
    testPolicy.mutate({ agent_did: agentDid, action, resource });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Policy Tester</h1>
        <p className="text-muted-foreground mt-1">See what your access rules would answer. Security policies and threat detection are not part of this test.</p>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-lg">Test Request</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleTest} className="space-y-4">
            <div>
              <label className="text-sm font-medium">Agent DID</label>
              <Input placeholder="did:trusthub:acme:..." value={agentDid} onChange={(e) => setAgentDid(e.target.value)} required />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-medium">Action</label>
                <Input value={action} onChange={(e) => setAction(e.target.value)} />
              </div>
              <div>
                <label className="text-sm font-medium">Resource</label>
                <Input value={resource} onChange={(e) => setResource(e.target.value)} />
              </div>
            </div>
            <Button type="submit" disabled={testPolicy.isPending}>
              {testPolicy.isPending ? "Evaluating..." : "Evaluate Policy"}
            </Button>
          </form>
          {testPolicy.error && <p role="alert" className="text-destructive text-sm mt-3">{testPolicy.error.message}</p>}
        </CardContent>
      </Card>

      {testPolicy.data && (
        <Card>
          <CardHeader><CardTitle className="text-lg">Result</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-center gap-3">
              <span className="text-sm font-medium">Decision:</span>
              <Badge
                variant={testPolicy.data.effect === "allow" ? "success" : testPolicy.data.effect === "deny" ? "destructive" : "warning"}
                className="text-lg px-4 py-1"
              >
                {testPolicy.data.effect.toUpperCase()}
              </Badge>
            </div>
            {testPolicy.data.matched_rule && (
              <div>
                <span className="text-sm font-medium">Matched Rule:</span>
                <span className="ml-2 font-mono text-sm">{testPolicy.data.matched_rule.name}</span>
              </div>
            )}
            <div>
              <span className="text-sm font-medium">Reason:</span>
              <span className="ml-2 text-sm text-muted-foreground">{testPolicy.data.reason}</span>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
