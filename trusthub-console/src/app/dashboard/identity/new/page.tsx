"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useCreateDid } from "@/lib/hooks/use-identity";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from "@/components/ui/card";

export default function CreateDIDPage() {
  const router = useRouter();
  const createDid = useCreateDid();
  const [org, setOrg] = useState("");
  const [entityType, setEntityType] = useState("agent");
  const [securityLevel, setSecurityLevel] = useState(3);
  const [capabilities, setCapabilities] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await createDid.mutateAsync({
        org: org || "default",
        entity_type: entityType,
        security_level: securityLevel,
        capabilities: capabilities ? capabilities.split(",").map((c) => c.trim()) : [],
      });
      router.push("/dashboard/identity");
    } catch {
      // Error shown via mutation state
    }
  };

  return (
    <div className="max-w-xl mx-auto">
      <h1 className="text-3xl font-bold mb-6">Create DID</h1>

      <form onSubmit={handleSubmit}>
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">New Decentralized Identifier</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="text-sm font-medium">Organization</label>
              <Input
                placeholder="e.g., acme"
                value={org}
                onChange={(e) => setOrg(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="text-sm font-medium">Entity Type</label>
              <Select value={entityType} onChange={(e) => setEntityType(e.target.value)}>
                <option value="agent">Agent</option>
                <option value="human">Human</option>
                <option value="organization">Organization</option>
                <option value="orchestrator">Orchestrator</option>
              </Select>
            </div>
            <div>
              <label className="text-sm font-medium">Security Level (NIST)</label>
              <Select value={securityLevel} onChange={(e) => setSecurityLevel(Number(e.target.value))}>
                <option value={2}>Level 2 (ML-DSA-44)</option>
                <option value={3}>Level 3 (ML-DSA-65)</option>
                <option value={5}>Level 5 (ML-DSA-87)</option>
              </Select>
            </div>
            <div>
              <label className="text-sm font-medium">Capabilities (comma-separated)</label>
              <Input
                placeholder="e.g., tool:search, tool:payment"
                value={capabilities}
                onChange={(e) => setCapabilities(e.target.value)}
              />
            </div>
            {createDid.error && (
              <p className="text-destructive text-sm">{createDid.error.message}</p>
            )}
          </CardContent>
          <CardFooter className="flex justify-between">
            <Button variant="outline" type="button" onClick={() => router.back()}>
              Cancel
            </Button>
            <Button type="submit" disabled={createDid.isPending}>
              {createDid.isPending ? "Creating..." : "Create DID"}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}
