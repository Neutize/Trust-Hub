"use client";

import { useState } from "react";
import { useCredentials } from "@/lib/hooks/use-ledger";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate } from "@/lib/utils/format";

export default function CredentialsPage() {
  const [subjectDid, setSubjectDid] = useState("");
  const { data, isLoading } = useCredentials(subjectDid ? { subject_did: subjectDid } : undefined);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Credentials</h1>
        <p className="text-muted-foreground mt-1">W3C Verifiable Credentials issued on the trust ledger</p>
      </div>

      <Input
        placeholder="Filter by subject DID..."
        value={subjectDid}
        onChange={(e) => setSubjectDid(e.target.value)}
        className="max-w-md"
      />

      <Card>
        <CardHeader><CardTitle className="text-lg">Credentials</CardTitle></CardHeader>
        <CardContent>
          {isLoading ? <TableSkeleton /> : !data?.credentials?.length ? (
            <EmptyState title="No credentials" description="No verifiable credentials found." />
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Issuer</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Subject</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Type</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Issued</th>
                </tr>
              </thead>
              <tbody>
                {data.credentials.map((cred) => (
                  <tr key={cred.entry_id} className="border-b border-border hover:bg-muted/50">
                    <td className="py-3 px-2 font-mono text-xs">{formatDid(cred.issuer_did, 24)}</td>
                    <td className="py-3 px-2 font-mono text-xs">{formatDid(cred.subject_did, 24)}</td>
                    <td className="py-3 px-2"><Badge variant="secondary">{cred.entry_type}</Badge></td>
                    <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(cred.timestamp)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
