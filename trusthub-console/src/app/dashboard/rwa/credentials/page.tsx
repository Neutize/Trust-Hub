"use client";

import { useState } from "react";
import { useRWACredentials, useIssueCredential } from "@/lib/hooks/use-rwa";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate } from "@/lib/utils/format";

const statusVariant = (status: string) => {
  switch (status) {
    case "active": return "success" as const;
    case "suspended": return "warning" as const;
    case "revoked":
    case "expired": return "destructive" as const;
    default: return "outline" as const;
  }
};

export default function CredentialsPage() {
  const [showForm, setShowForm] = useState(false);
  const [propertyId, setPropertyId] = useState("");
  const [jurisdictionId, setJurisdictionId] = useState("");
  const [ownerDid, setOwnerDid] = useState("");
  const [propertyType, setPropertyType] = useState("");
  const { data, isLoading, error } = useRWACredentials({ limit: 50 });
  const issue = useIssueCredential();

  const handleIssue = async () => {
    if (!propertyId || !jurisdictionId || !ownerDid || !propertyType) return;
    await issue.mutateAsync({ property_id: propertyId, jurisdiction_id: jurisdictionId, owner_did: ownerDid, property_type: propertyType });
    setPropertyId("");
    setJurisdictionId("");
    setOwnerDid("");
    setPropertyType("");
    setShowForm(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Property Credentials</h1>
          <p className="text-muted-foreground mt-1">Issue and manage property credentials for real-world assets</p>
        </div>
        <Button onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "Issue Credential"}
        </Button>
      </div>

      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Issue New Credential</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Property ID" value={propertyId} onChange={(e) => setPropertyId(e.target.value)} />
              <Input placeholder="Jurisdiction ID" value={jurisdictionId} onChange={(e) => setJurisdictionId(e.target.value)} />
              <Input placeholder="Owner DID" value={ownerDid} onChange={(e) => setOwnerDid(e.target.value)} />
              <Input placeholder="Property type" value={propertyType} onChange={(e) => setPropertyType(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handleIssue} disabled={issue.isPending}>
              {issue.isPending ? "Issuing..." : "Issue Credential"}
            </Button>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Credentials ({data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <TableSkeleton cols={6} />
          ) : error ? (
            <p className="text-destructive text-sm">Failed to load credentials: {error.message}</p>
          ) : !data?.credentials?.length ? (
            <EmptyState
              title="No credentials"
              description="Issue your first property credential to get started."
              action={{ label: "Issue Credential", onClick: () => setShowForm(true) }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Property ID</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Type</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Owner</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Jurisdiction</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Issued</th>
                  </tr>
                </thead>
                <tbody>
                  {data.credentials.map((c) => (
                    <tr key={c.credential_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{c.property_id}</td>
                      <td className="py-3 px-2"><Badge variant="secondary">{c.property_type}</Badge></td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(c.owner_did, 24)}</td>
                      <td className="py-3 px-2">{c.jurisdiction_id}</td>
                      <td className="py-3 px-2"><Badge variant={statusVariant(c.status)}>{c.status}</Badge></td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(c.issued_at)}</td>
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
